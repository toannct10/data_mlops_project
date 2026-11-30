from datetime import UTC, datetime, timedelta

import pytest

from src.monitoring import system_status as s
from src.monitoring.cloud_pipeline import record_stage

NOW = datetime(2026, 11, 30, 12, 0, tzinfo=UTC)


def ago(seconds):
    return (NOW - timedelta(seconds=seconds)).isoformat()


class FakeProm:
    def __init__(self, values=None, tables=None):
        self.values, self.tables = values or {}, tables or {}

    def value(self, expression):
        return next((v for k, v in self.values.items() if k in expression), None)

    def rows(self, expression):
        return next((v for k, v in self.tables.items() if expression.startswith(k)), [])


@pytest.mark.parametrize(
    ("age", "expected"),
    [(60, s.HEALTHY), (900, s.WARNING), (3600, s.CRITICAL)],
)
def test_old_task_results_are_never_shown_as_current(age, expected):
    record = {"status": "SUCCESS", "observed_at_utc": ago(age), "details": {"status": "IDLE"}}
    result = s.stage_item("dbt models", record, NOW, True)
    assert result["status"] == expected
    assert ("STALE" in result["detail"]) == (expected != s.HEALTHY)
    assert result["observed_at"] == NOW - timedelta(seconds=age)


def test_failed_and_missing_task_results():
    failed = {"status": "FAILED", "observed_at_utc": ago(30), "error_category": "RuntimeError"}
    assert s.stage_item("Snowflake load", failed, NOW, True)["status"] == s.CRITICAL
    assert s.stage_item("Snowflake load", None, NOW, True)["status"] == s.UNKNOWN
    assert s.stage_item("Snowflake load", None, NOW, False)["status"] == s.OFF


def test_idle_run_says_no_data_was_processed():
    record = {"status": "SUCCESS", "observed_at_utc": ago(30), "details": {"status": "IDLE"}}
    detail = s.stage_item("dbt models", record, NOW, True)["detail"]
    assert "no new data" in detail and "no data movement recorded" in detail
    gate = s.stage_item("Sync quality gate", record, NOW, True, moves_data=False)["detail"]
    assert "movement" not in gate and "no new data" in gate


def test_sync_backlog_is_graded_by_waiting_time(monkeypatch):
    monkeypatch.delenv("FOODY_PORTABLE_MODE", raising=False)
    records = {"quality_gate": {"status": "SUCCESS", "observed_at_utc": ago(30)}}

    def backlog(pending, seconds):
        database = {"ok": True, "pending": pending,
                    "oldest": None if seconds is None else NOW - timedelta(seconds=seconds)}
        return s.sync_items(records, database, NOW)[-1]["status"]

    assert backlog(0, None) == s.HEALTHY
    assert backlog(2, 60) == s.HEALTHY
    assert backlog(2, 900) == s.WARNING
    assert backlog(2, 7200) == s.CRITICAL
    assert s.sync_items(records, {"ok": False, "error": "x"}, NOW)[-1]["status"] == s.UNKNOWN
    assert {e["status"] for e in s.sync_items({}, {"ok": True, "pending": 5}, NOW)} == {s.OFF}


def test_overall_status_prefers_the_worst_and_never_treats_unknown_as_healthy():
    assert s.worst([s.HEALTHY, s.OFF]) == s.HEALTHY
    assert s.worst([s.HEALTHY, s.UNKNOWN]) == s.UNKNOWN
    assert s.worst([s.UNKNOWN, s.WARNING]) == s.WARNING
    assert s.worst([s.WARNING, s.CRITICAL]) == s.CRITICAL
    assert s.worst([s.OFF]) == s.UNKNOWN


def test_missing_host_metrics_are_unknown_not_zero():
    rows = s.host_resources(FakeProm())
    assert [r["status"] for r in rows] == [s.UNKNOWN] * 3
    assert all(r["percent"] is None for r in rows)
    graded = s.host_resources(FakeProm({"node_cpu": 10.0, "node_memory": 85.0, "node_filesystem": 95.0}))
    assert [r["status"] for r in graded] == [s.HEALTHY, s.WARNING, s.CRITICAL]


def test_containers_ignore_finished_jobs_and_flag_unready_ones():
    def labels(pod):
        return {"namespace": "foody", "pod": pod, "container": "c"}

    prom = FakeProm(tables={
        "kube_pod_container_status_ready": [(labels("web"), 1.0), (labels("job"), 0.0), (labels("api"), 0.0)],
        "kube_pod_status_phase": [({"namespace": "foody", "pod": "job"}, 1.0)],
        "increase(kube_pod_container_status_restarts_total": [(labels("web"), 2.0)],
    })
    rows = s.containers(prom)
    assert [(r["pod"], r["status"]) for r in rows] == [("api", s.CRITICAL), ("web", s.WARNING)]
    assert s.container_item(rows, prom)["status"] == s.CRITICAL
    assert s.container_item([], prom)["status"] == s.UNKNOWN


def test_airflow_scheduler_must_be_healthy():
    def result(scheduler):
        body = {"metadatabase": {"status": "healthy"}, "scheduler": {"status": scheduler},
                "triggerer": {"status": "healthy"}}
        return {"state": "UP", "ms": 1.0, "body": body}

    assert s.airflow_item(result("healthy"))["status"] == s.HEALTHY
    assert s.airflow_item(result("unhealthy"))["status"] == s.CRITICAL
    assert s.airflow_item({"state": "ABSENT"})["status"] == s.OFF


def test_snapshot_with_every_source_down_reports_no_healthy_component(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for name in s.URLS:
        monkeypatch.setenv(f"FOODY_HEALTH_{name.upper()}_URL", "http://127.0.0.1:9/health")
    monkeypatch.setenv("FOODY_PROMETHEUS_URL", "http://127.0.0.1:9")

    def broken():
        raise OSError("down")

    snapshot = s.collect(connect=broken)
    statuses = [e["status"] for group in snapshot["groups"].values() for e in group]
    assert snapshot["overall"] == s.CRITICAL and snapshot["alerts"] is None
    assert s.HEALTHY not in statuses


def test_status_ledger_keeps_the_time_data_last_moved(monkeypatch, tmp_path):
    monkeypatch.setattr("src.monitoring.cloud_pipeline.DIRECTORY", tmp_path)
    moved = record_stage("snowflake_load", "SUCCESS", run_id="a", details={"status": "SUCCESS", "s3_events": 3})
    idle = record_stage("snowflake_load", "SUCCESS", run_id="b", details={"status": "IDLE", "s3_events": 0})
    failed = record_stage("snowflake_load", "FAILED", run_id="c")
    assert moved["last_activity_utc"] == moved["observed_at_utc"]
    assert idle["last_activity_utc"] == failed["last_activity_utc"] == moved["observed_at_utc"]


def test_rag_follows_the_backend_view_of_the_index(tmp_path):
    manifest = tmp_path / "index_manifest.json"
    manifest.write_text('{"document_count": 1200}', "utf-8")

    def status(state, available):
        backend = {"state": state, "body": {"vector_index_available": available}}
        return s.rag_item(backend, FakeProm(), manifest)

    assert status("UP", True)["status"] == s.HEALTHY and "1,200" in status("UP", True)["detail"]
    assert status("UP", False)["status"] == s.CRITICAL
    assert status("DOWN", True)["status"] == s.CRITICAL
    assert s.rag_item({"state": "UP"}, FakeProm(), tmp_path / "missing.json")["status"] == s.CRITICAL
