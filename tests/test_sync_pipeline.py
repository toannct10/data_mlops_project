import re
from pathlib import Path

import pytest

from src import snowflake_auth
from src.monitoring.cloud_pipeline import record_stage
from src.ordering import review_automation, sales_automation
from src.portable import control

ROOT = Path(__file__).resolve().parents[1]


def test_key_file_takes_precedence_over_password(monkeypatch):
    monkeypatch.setenv("SNOWFLAKE_PASSWORD", "x")
    monkeypatch.delenv("SNOWFLAKE_PRIVATE_KEY_FILE", raising=False)
    assert snowflake_auth.credentials() == {"password": "x"}
    monkeypatch.setenv("SNOWFLAKE_PRIVATE_KEY_FILE", "/key.p8")
    assert snowflake_auth.credentials() == {"private_key_file": "/key.p8"}


def test_compose_sales_boundary_is_accepted_by_the_pipeline():
    compose = (ROOT / "docker-compose.portable.yml").read_text("utf-8")
    default = re.search(r"FOODY_PUBLIC_SALES_MIN_SEQUENCE: \$\{\w+:-(\d+)\}", compose)
    assert default and int(default.group(1)) >= 1


def test_sales_boundary_below_one_is_rejected(monkeypatch):
    monkeypatch.setenv("FOODY_PUBLIC_SALES_MIN_SEQUENCE", "0")
    with pytest.raises(ValueError):
        sales_automation.eligible_events(None)


def test_sales_refresh_rebuilds_every_mart_that_reads_orders():
    marts = ROOT / "dbt_foody/foody_analytics/models/marts"
    readers = {p.stem for p in marts.glob("*.sql") if "ref('stg_orders')" in p.read_text("utf-8")}
    assert readers <= set(sales_automation.SALES_MODELS)


def test_idle_batches_do_not_start_dbt(monkeypatch):
    monkeypatch.setattr(sales_automation, "run_dbt", lambda *a, **k: pytest.fail("dbt ran"))
    assert sales_automation.refresh_marts({"event_ids": []})["status"] == "IDLE"
    assert review_automation.refresh_marts({"status": "IDLE"})["status"] == "IDLE"


def test_failed_review_dbt_build_does_not_acknowledge(monkeypatch):
    class Failed:
        returncode, stdout = 1, "boom"

    monkeypatch.setattr(sales_automation, "run_dbt", lambda *a, **k: Failed())
    monkeypatch.setattr(review_automation, "connection", lambda: pytest.fail("acknowledged"))
    with pytest.raises(RuntimeError, match="remain unacknowledged"):
        review_automation.refresh_marts({"review_ids": ["r1"]})


def test_mart_grain_never_depends_on_the_restaurant_name():
    marts = ROOT / "dbt_foody/foody_analytics/models/marts"
    for model in marts.glob("*.sql"):
        sql = model.read_text("utf-8")
        for clause in re.findall(r"group by(.*?)(?:\n\s*\)|\Z)", sql, re.S | re.I):
            assert "restaurant_name" not in clause, model.name
        assert "'restaurant_name'" not in sql, model.name
        assert (ROOT / f"dbt_foody/foody_analytics/tests/assert_{model.stem}_grain.sql").exists()


def test_missing_restaurant_names_are_filled_and_committed():
    calls = []

    class Cloud:
        def cursor(self):
            return self

        def execute(self, sql, params):
            calls.append((sql, params))

        def commit(self):
            calls.append("commit")

    sales_automation.backfill_restaurant_names(Cloud(), "T", [("2642", "Quán A"), ("145", None)])
    assert calls[0][1] == ("Quán A", "2642") and "IS NULL" in calls[0][0]
    assert calls[1:] == ["commit"]


def test_later_success_in_same_run_keeps_failure_visible(tmp_path, monkeypatch):
    monkeypatch.setattr("src.monitoring.cloud_pipeline.DIRECTORY", tmp_path)
    record_stage("snowflake_load", "FAILED", run_id="r1", error_category="Boom")
    assert record_stage("snowflake_load", "SUCCESS", run_id="r1")["status"] == "FAILED"
    assert record_stage("snowflake_load", "SUCCESS", run_id="r2")["status"] == "SUCCESS"


def cloud_env(monkeypatch, **extra):
    values = {
        "FOODY_PORTABLE_MODE": "cloud",
        "SNOWFLAKE_DATABASE": "FOODY_PORTABLE",
        "FOODY_S3_PREFIX": "foody-portable",
        "SNOWFLAKE_ACCOUNT": "shared-account",
        **extra,
    }
    for name, value in values.items():
        monkeypatch.setenv(name, value)
    for name in ("FOODY_S3_BUCKET", "SNOWFLAKE_USER", "SNOWFLAKE_PASSWORD"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(control, "BLOCKED_ACCOUNT_SHA256", control._digest("shared-account"))


def test_shared_account_needs_explicit_opt_in(monkeypatch):
    cloud_env(monkeypatch, PORTABLE_ALLOW_SHARED_ACCOUNT="true")
    # Passes the account guard and stops at the next check.
    with pytest.raises(control.PortableConfigurationError, match="Missing private cloud settings"):
        control.cloud_preflight()


def test_opt_in_never_unblocks_the_original_database(monkeypatch):
    cloud_env(monkeypatch, PORTABLE_ALLOW_SHARED_ACCOUNT="true", SNOWFLAKE_DATABASE="FOODY")
    with pytest.raises(control.PortableConfigurationError, match="bucket/database are blocked"):
        control.cloud_preflight()


def test_setup_sql_only_creates_project_objects():
    sql = (ROOT / "sql/snowflake/portable_setup.sql").read_text("utf-8")
    code = "\n".join(line for line in sql.splitlines() if not line.startswith("--"))
    assert not re.search(r"\b(DROP|TRUNCATE|DELETE\s+FROM|REPLACE)\b", code)
    named = re.findall(r"CREATE (?:RESOURCE MONITOR|WAREHOUSE|ROLE|USER|DATABASE|SCHEMA|TABLE)"
                       r"(?: IF NOT EXISTS)? ([A-Z0-9_.]+)", code)
    assert named and all(name.startswith("FOODY_PORTABLE") for name in named)
