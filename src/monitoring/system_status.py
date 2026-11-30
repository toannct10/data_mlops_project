"""Live component status for the System Monitor page.

Every value is read at request time from the component itself, PostgreSQL, Prometheus
or the Airflow status ledger. A source that cannot be read is UNKNOWN or CRITICAL,
never HEALTHY, and an old observation is reported as old.
"""

import json
import math
import os
import socket
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter
from urllib.parse import urlsplit

import requests

HEALTHY = "HEALTHY"
WARNING = "WARNING"
CRITICAL = "CRITICAL"
UNKNOWN = "UNKNOWN"
OFF = "NOT ENABLED"
LEVELS = (CRITICAL, WARNING, UNKNOWN, HEALTHY, OFF)

URLS = {
    "backend": "http://rag-backend:8000/health",
    "qwen": "http://qwen:8193/health",
    "airflow": "http://airflow:8080/health",
    "prometheus": "http://prometheus:9090/-/healthy",
    "grafana": "http://grafana:3000/api/health",
}
# Compose starts these only with a profile; a name that does not resolve means "not started".
OPTIONAL = {"qwen", "airflow", "prometheus", "grafana"}
LEDGER = Path("outputs/airflow/cloud_status")
ANALYSIS_CACHE = Path("state/live_review_analysis.sqlite3")
PHOBERT_MODEL = Path("models/phobert_absa/absa.pt")
# The sync DAG runs every two minutes and each task may take up to five.
LEDGER_WARNING_SECONDS = 600
LEDGER_CRITICAL_SECONDS = 1800
# Seconds an item may wait for sync or analysis before it is reported.
BACKLOG_SECONDS = 600
ANALYSIS_BACKLOG_SECONDS = 300
NAMESPACES = 'namespace=~"foody|argocd"'
CONTAINERS = NAMESPACES + ',container!="",container!="POD"'


def item(name, status, detail, source, observed=None):
    return {
        "component": name,
        "status": status,
        "detail": detail,
        "source": source,
        "observed_at": observed or datetime.now(UTC),
    }


def worst(statuses):
    present = [s for s in statuses if s != OFF]
    return min(present, key=LEVELS.index) if present else UNKNOWN


def grade(value, warning, critical):
    if value is None:
        return UNKNOWN
    return CRITICAL if value >= critical else WARNING if value >= warning else HEALTHY


def age_text(seconds):
    if seconds is None:
        return "never"
    seconds = int(max(0, seconds))
    if seconds < 120:
        return f"{seconds} s ago"
    if seconds < 7200:
        return f"{seconds // 60} min ago"
    if seconds < 172800:
        return f"{seconds // 3600} h ago"
    return f"{seconds // 86400} days ago"


def parse_time(text):
    try:
        value = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        return None
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def seconds_since(text, now):
    value = parse_time(text) if text else None
    return None if value is None else (now - value).total_seconds()


def service_url(name):
    return os.getenv(f"FOODY_HEALTH_{name.upper()}_URL", URLS[name])


def probe(name, timeout=3):
    """Call one health endpoint now. Returns state UP, DOWN or ABSENT."""
    url = service_url(name)
    started = perf_counter()
    try:
        socket.getaddrinfo(urlsplit(url).hostname, None)
    except OSError:
        return {"state": "ABSENT" if name in OPTIONAL else "DOWN", "error": "name not found"}
    try:
        with requests.Session() as session:
            session.trust_env = False
            response = session.get(url, timeout=timeout)
        elapsed = (perf_counter() - started) * 1000
        try:
            body = response.json()
        except ValueError:
            body = {}
        return {
            "state": "UP" if response.status_code == 200 else "DOWN",
            "error": None if response.status_code == 200 else f"HTTP {response.status_code}",
            "ms": elapsed,
            "body": body if isinstance(body, dict) else {},
        }
    except requests.RequestException as error:
        return {"state": "DOWN", "error": type(error).__name__}


def service_item(label, result, extra="", source="health endpoint"):
    if result["state"] == "ABSENT":
        return item(label, OFF, "Service is not running in this deployment", source)
    if result["state"] == "DOWN":
        return item(label, CRITICAL, f"Health check failed: {result['error']}", source)
    return item(label, HEALTHY, f"Responded in {result['ms']:.0f} ms{extra}", source)


class Prometheus:
    """Instant queries. None means Prometheus did not answer; [] means no sample."""

    def __init__(self, base=None, timeout=3):
        self.base = (base or os.getenv("FOODY_PROMETHEUS_URL", "http://prometheus:9090")).rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.trust_env = False
        self.reachable = True

    def get(self, path, **params):
        if not self.reachable:
            return None
        try:
            response = self.session.get(self.base + path, params=params, timeout=self.timeout)
            response.raise_for_status()
            payload = response.json()
        except (requests.ConnectionError, requests.Timeout):
            self.reachable = False
            return None
        except (requests.RequestException, ValueError):
            return None
        return payload.get("data") if payload.get("status") == "success" else None

    def rows(self, expression):
        data = self.get("/api/v1/query", query=expression)
        if data is None:
            return None
        rows = []
        for entry in data.get("result", []):
            value = float(entry["value"][1])
            if math.isfinite(value):
                rows.append((entry.get("metric", {}), value))
        return rows

    def value(self, expression):
        rows = self.rows(expression)
        return rows[0][1] if rows else None


def api_item(result, prom):
    base = service_item("Backend API", result)
    if base["status"] != HEALTHY:
        return base
    total = prom.value("sum(increase(foody_api_requests_total[15m]))")
    errors = prom.value('sum(increase(foody_api_requests_total{status=~"5.."}[15m]))') or 0
    if total is None:
        base["detail"] += "; request metrics unavailable"
        return base
    base["detail"] += f"; last 15 min: {total:.0f} requests, {errors:.0f} server errors"
    if errors >= 1:
        base["status"] = CRITICAL if total and errors / total > 0.25 else WARNING
    base["source"] = "health endpoint, Prometheus"
    return base


def qwen_item(result, prom):
    base = service_item("Qwen LLM", result)
    if base["status"] != HEALTHY:
        return base
    calls = prom.value("sum(increase(foody_model_gateway_requests_total[15m]))")
    failed = prom.value('sum(increase(foody_model_gateway_requests_total{status="failure"}[15m]))') or 0
    p95 = prom.value(
        "histogram_quantile(0.95, sum by (le) (rate(foody_model_gateway_latency_seconds_bucket[15m])))"
    )
    if calls is None or calls < 0.5:
        base["detail"] += "; no generation measured in the last 15 min"
        return base
    base["detail"] += f"; last 15 min: {calls:.0f} generations, {failed:.0f} failed"
    if p95 is not None:
        base["detail"] += f", p95 {p95:.0f} s"
    if failed >= 1 or (p95 is not None and p95 > 90):
        base["status"] = WARNING
    base["source"] = "health endpoint, Prometheus"
    return base


def active_manifest():
    """Index manifest of the RAG version configured for this deployment."""
    from src.demo import demo_config

    return Path(demo_config()["embedding_manifest"])


def rag_item(backend, prom, manifest=None):
    source = "index manifest, backend health, Prometheus"
    try:
        details = json.loads(Path(manifest or active_manifest()).read_text("utf-8"))
        documents = details.get("document_count")
    except (OSError, ValueError, KeyError):
        return item("Review RAG", CRITICAL, "Search index manifest cannot be read", source)
    index = f"index of {documents:,} reviews" if documents else "index present"
    if backend["state"] != "UP":
        return item("Review RAG", CRITICAL, f"{index}; backend that serves it is down", source)
    if backend.get("body", {}).get("vector_index_available") is False:
        return item("Review RAG", CRITICAL, "Backend reports the search index as unavailable", source)
    total = prom.value("sum(increase(foody_rag_requests_total[15m]))")
    errors = prom.value('sum(increase(foody_rag_requests_total{status="error"}[15m]))') or 0
    if total is None:
        return item("Review RAG", HEALTHY, f"{index}; no request metric recorded yet", source)
    return item(
        "Review RAG",
        WARNING if errors >= 1 else HEALTHY,
        f"{index}; last 15 min: {total:.0f} requests, {errors:.0f} errors",
        source,
    )


def phobert_item(connect, now, model=PHOBERT_MODEL, cache=ANALYSIS_CACHE, excluded=()):
    """Judge the review worker by its own results and by reviews still waiting."""
    source = "model file, analysis results, PostgreSQL"
    if not Path(model).is_file():
        return item("PhoBERT analysis", CRITICAL, "Model file is missing", source)
    if os.getenv("FOODY_PUBLIC_REVIEW_ANALYSIS_ENABLED") != "true":
        return item("PhoBERT analysis", OFF, "Review analysis worker is disabled", source)
    results = {}
    if Path(cache).exists():
        try:
            with sqlite3.connect(Path(cache).resolve().as_uri() + "?mode=ro", uri=True, timeout=2) as db:
                results = dict(db.execute("SELECT review_id,status FROM predictions").fetchall())
        except sqlite3.Error:
            return item("PhoBERT analysis", UNKNOWN, "Analysis results cannot be read", source)
    try:
        with connect() as conn:
            reviews = conn.execute(
                "SELECT review_id,created_at FROM public_ordering_review"
                " WHERE length(trim(review_text))>0 ORDER BY created_at DESC LIMIT 100"
            ).fetchall()
    except Exception as error:
        return item("PhoBERT analysis", UNKNOWN, f"Reviews cannot be read: {type(error).__name__}", source)
    reviews = [(rid, created) for rid, created in reviews if rid not in excluded]
    if not reviews:
        return item("PhoBERT analysis", UNKNOWN, "No review submitted yet, so inference is unobserved", source)
    done = sum(results.get(rid) == "SUCCESS" for rid, _ in reviews)
    failed = sum(results.get(rid) == "FAILED" for rid, _ in reviews)
    waiting = [created for rid, created in reviews if results.get(rid) not in ("SUCCESS", "FAILED")]
    overdue = [c for c in waiting if (now - c).total_seconds() > ANALYSIS_BACKLOG_SECONDS]
    detail = f"newest {len(reviews)} reviews: {done} analysed, {failed} failed, {len(waiting)} waiting"
    return item("PhoBERT analysis", WARNING if failed or overdue else HEALTHY, detail, source)


def database_state(connect):
    """Database reachability plus the number of outbox events not yet synchronised."""
    started = perf_counter()
    try:
        with connect() as conn:
            conn.execute("SELECT 1")
            elapsed = (perf_counter() - started) * 1000
            pending, oldest = conn.execute(
                "SELECT count(*), min(e.event_timestamp) FROM online_event_outbox e"
                " WHERE NOT EXISTS (SELECT 1 FROM live_sync_state s WHERE s.cloud_status='SYNCED' AND ("
                "(s.entity_type='order' AND s.entity_id='outbox:'||e.event_id) OR "
                "(s.entity_type='review' AND e.event_type='REVIEW_SUBMITTED' AND s.entity_id=e.entity_id)))"
            ).fetchone()
        return {"ok": True, "ms": elapsed, "pending": pending, "oldest": oldest}
    except Exception as error:
        return {"ok": False, "error": type(error).__name__}


def database_item(state):
    if not state["ok"]:
        return item("PostgreSQL", CRITICAL, f"Query failed: {state['error']}", "SELECT 1")
    return item("PostgreSQL", HEALTHY, f"Query answered in {state['ms']:.0f} ms", "SELECT 1")


def airflow_item(result):
    base = service_item("Airflow", result)
    if base["status"] != HEALTHY:
        return base
    body = result.get("body", {})
    parts = {k: (body.get(k) or {}).get("status") for k in ("metadatabase", "scheduler", "triggerer")}
    base["detail"] = ", ".join(f"{k} {v or 'unknown'}" for k, v in parts.items())
    if parts["metadatabase"] != "healthy" or parts["scheduler"] != "healthy":
        base["status"] = CRITICAL
    elif parts["triggerer"] != "healthy":
        base["status"] = WARNING
    return base


def read_ledger(directory=LEDGER):
    records = {}
    for stage in ("outbox_export", "snowflake_load", "dbt_build", "quality_gate"):
        try:
            records[stage] = json.loads((Path(directory) / f"{stage}.json").read_text("utf-8"))
        except (OSError, ValueError):
            pass
    return records


def sync_enabled(records):
    return bool(records) or os.getenv("FOODY_PORTABLE_MODE") == "cloud"


def stage_item(label, record, now, enabled, *, moves_data=True):
    source = "Airflow task status file"
    if not enabled:
        return item(label, OFF, "Cloud synchronisation has never run here", source)
    if not record:
        return item(label, UNKNOWN, "No task result recorded yet", source)
    age = seconds_since(record.get("observed_at_utc"), now)
    if age is None:
        return item(label, UNKNOWN, "Task result has no readable time", source)
    observed = parse_time(record["observed_at_utc"])
    moved = seconds_since(record.get("last_activity_utc"), now)
    activity = "no data movement recorded yet" if moved is None else f"data last processed {age_text(moved)}"
    if record.get("status") == "FAILED":
        status = CRITICAL
        detail = f"Last run failed {age_text(age)} ({record.get('error_category') or 'no category'})"
    else:
        status = grade(age, LEDGER_WARNING_SECONDS, LEDGER_CRITICAL_SECONDS)
        idle = (record.get("details") or {}).get("status") == "IDLE"
        if status == HEALTHY:
            detail = f"Checked {age_text(age)}: " + ("no new data to process" if idle else "succeeded")
        else:
            detail = f"STALE: the last result is from {age_text(age)}; current state is unknown"
    if moves_data:
        detail = f"{detail}; {activity}"
    return item(label, status, detail, source, observed)


def sync_items(records, database, now):
    enabled = sync_enabled(records)
    items = [
        stage_item("Event export to S3", records.get("outbox_export"), now, enabled),
        stage_item("Snowflake load", records.get("snowflake_load"), now, enabled),
        stage_item("dbt models", records.get("dbt_build"), now, enabled),
        stage_item("Sync quality gate", records.get("quality_gate"), now, enabled, moves_data=False),
    ]
    source = "PostgreSQL outbox and sync receipts"
    if not enabled:
        items.append(item("Sync backlog", OFF, "Cloud synchronisation has never run here", source))
    elif not database["ok"]:
        items.append(item("Sync backlog", UNKNOWN, "PostgreSQL cannot be read", source))
    elif not database["pending"]:
        items.append(item("Sync backlog", HEALTHY, "Every committed event is synchronised", source))
    else:
        waited = (now - database["oldest"]).total_seconds()
        status = grade(waited, BACKLOG_SECONDS, LEDGER_CRITICAL_SECONDS)
        items.append(item(
            "Sync backlog", status,
            f"{database['pending']} events waiting, oldest created {age_text(waited)}", source,
        ))
    return items


def prometheus_item(result, prom):
    base = service_item("Prometheus", result)
    if base["status"] != HEALTHY:
        return base
    targets = prom.rows("up")
    if not targets:
        return item("Prometheus", WARNING, "Running, but no scrape result is available", "query API")
    down = sorted({m.get("job", "?") for m, value in targets if value != 1})
    detail = f"{len(targets) - sum(v != 1 for _, v in targets)}/{len(targets)} targets up"
    if down:
        detail += "; down: " + ", ".join(down)
    return item("Prometheus", WARNING if down else HEALTHY, detail, "health endpoint, query API")


def grafana_item(result):
    base = service_item("Grafana", result)
    if base["status"] == HEALTHY and result.get("body", {}).get("database") != "ok":
        base.update(status=WARNING, detail="Responding, but its database is not ok")
    return base


def host_resources(prom):
    """CPU, memory and disk of the machine, from node-exporter through Prometheus."""
    specs = (
        ("CPU", '100*(1-avg(rate(node_cpu_seconds_total{mode="idle"}[5m])))', 80, 95),
        ("Memory", "100*(1-node_memory_MemAvailable_bytes/node_memory_MemTotal_bytes)", 80, 90),
        # Inside kind the EC2 disk is visible at /var, not at /.
        ("Disk", '100*(1-node_filesystem_avail_bytes{mountpoint="/var"}'
                 '/node_filesystem_size_bytes{mountpoint="/var"})', 80, 90),
    )
    rows = []
    for name, expression, warning, critical in specs:
        value = prom.value(expression)
        detail = "No host metric source" if value is None else f"{value:.1f}% used"
        rows.append(
            item(name, grade(value, warning, critical), detail, "node-exporter via Prometheus")
            | {"percent": value}
        )
    return rows


def containers(prom):
    """Kubernetes containers with readiness, recent restarts, CPU and memory."""
    ready = prom.rows(f"kube_pod_container_status_ready{{{NAMESPACES}}}")
    if not ready:
        return []

    def table(expression):
        return {
            (m.get("namespace"), m.get("pod"), m.get("container")): value
            for m, value in prom.rows(expression) or []
        }

    restarts = table(f"increase(kube_pod_container_status_restarts_total{{{NAMESPACES}}}[15m])")
    memory = table(f"container_memory_working_set_bytes{{{CONTAINERS}}}")
    cpu = table(f"rate(container_cpu_usage_seconds_total{{{CONTAINERS}}}[5m])")
    finished = {
        (m.get("namespace"), m.get("pod"))
        for m, _ in prom.rows(f'kube_pod_status_phase{{{NAMESPACES},phase="Succeeded"}}==1') or []
    }
    rows = []
    for metric, value in ready:
        key = (metric.get("namespace"), metric.get("pod"), metric.get("container"))
        if key[:2] in finished:
            continue
        recent = restarts.get(key, 0)
        status = CRITICAL if value != 1 else WARNING if recent >= 0.5 else HEALTHY
        rows.append({
            "namespace": key[0], "pod": key[1], "container": key[2], "status": status,
            "ready": value == 1, "restarts_15m": round(recent),
            "cpu_cores": cpu.get(key),
            "memory_mib": None if key not in memory else memory[key] / 1048576,
        })
    return sorted(rows, key=lambda r: (LEVELS.index(r["status"]), r["namespace"], r["pod"]))


def container_item(rows, prom):
    source = "kube-state-metrics and cAdvisor via Prometheus"
    if not rows:
        return item("Containers", UNKNOWN, "No container metric source", source)
    missing = prom.rows(
        f"kube_deployment_spec_replicas{{{NAMESPACES}}}"
        f" > kube_deployment_status_replicas_available{{{NAMESPACES}}}"
    ) or []
    bad = sum(r["status"] == CRITICAL for r in rows)
    restarted = sum(r["status"] == WARNING for r in rows)
    detail = f"{len(rows) - bad}/{len(rows)} containers ready, {restarted} restarted in 15 min"
    if missing:
        detail += "; unavailable deployments: " + ", ".join(m.get("deployment", "?") for m, _ in missing)
    status = CRITICAL if bad or missing else WARNING if restarted else HEALTHY
    return item("Containers", status, detail, source)


def firing_alerts(prom):
    """None means unknown; [] means Prometheus reports no firing alert."""
    data = prom.get("/api/v1/alerts")
    if data is None:
        return None
    return [
        {
            "alert": a.get("labels", {}).get("alertname"),
            "severity": a.get("labels", {}).get("severity", "warning"),
            "summary": a.get("annotations", {}).get("summary", ""),
            "active_since": a.get("activeAt"),
        }
        for a in data.get("alerts", [])
        if a.get("state") == "firing"
    ]


def collect(connect=None, now=None):
    """One complete, uncached snapshot. Slow or missing sources are bounded by timeouts."""
    if connect is None:
        import psycopg

        def connect():
            return psycopg.connect(
                os.environ["FOODY_DATABASE_URL"], connect_timeout=3,
                options="-c statement_timeout=3000 -c default_transaction_read_only=on",
            )

    now = now or datetime.now(UTC)
    with ThreadPoolExecutor(max_workers=len(URLS) + 1) as pool:
        probes = {name: pool.submit(probe, name) for name in URLS}
        database_future = pool.submit(database_state, connect)
        probes = {name: future.result() for name, future in probes.items()}
        database = database_future.result()
    prom = Prometheus()
    if probes["prometheus"]["state"] != "UP":
        prom.reachable = False
    try:
        from src.ui.recent_reviews import test_review_ids

        excluded = test_review_ids()
    except Exception:
        excluded = set()
    records = read_ledger()
    rows = containers(prom)
    groups = {
        "Application and AI": [
            api_item(probes["backend"], prom),
            database_item(database),
            qwen_item(probes["qwen"], prom),
            rag_item(probes["backend"], prom),
            phobert_item(connect, now, excluded=excluded),
        ],
        "Data pipeline": [airflow_item(probes["airflow"]), *sync_items(records, database, now)],
        "Infrastructure": [*host_resources(prom), container_item(rows, prom)],
        "Observability": [prometheus_item(probes["prometheus"], prom), grafana_item(probes["grafana"])],
    }
    alerts = firing_alerts(prom)
    statuses = [entry["status"] for entries in groups.values() for entry in entries]
    if alerts:
        statuses += [CRITICAL if a["severity"] == "critical" else WARNING for a in alerts]
    return {
        "collected_at": datetime.now(UTC),
        "overall": worst(statuses),
        "groups": groups,
        "containers": rows,
        "alerts": alerts,
    }
