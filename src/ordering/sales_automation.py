"""Scoped Sales orchestration through the existing publisher/RAW/dbt pipeline.

The existing sync-state store holds per-event receipts (outbox:<UUID>). New
status events remain eligible even after an earlier event for that order syncs.
Receipts are committed only after the selected Sales marts refresh succeeds.
"""

import json
import os
import subprocess
import sys
from datetime import datetime

from src.warehouse.loader import connection

KINDS = ("ORDER_CREATED", "STATUS_CHANGED", "ORDER_DELIVERED", "ORDER_CANCELLED")
SALES_MODELS = ("stg_orders", "mart_daily_sales", "mart_monthly_sales",
                "mart_restaurant_performance", "mart_cross_analysis")


def eligible_events(conn, event_ids=None):
    floor = int(os.environ["FOODY_PUBLIC_SALES_MIN_SEQUENCE"])
    if floor < 1:
        raise ValueError("An explicitly reviewed Sales sequence boundary is required")
    predicate = " AND e.event_id=ANY(%s)" if event_ids is not None else " AND COALESCE(s.cloud_status,'')<>'SYNCED'"
    rows = conn.execute(
        """SELECT e.event_id,e.event_sequence,e.payload FROM online_event_outbox e
        JOIN fact_order o ON o.order_id=e.entity_id AND o.restaurant_id=e.restaurant_id
        LEFT JOIN live_sync_state s ON s.entity_type='order' AND s.entity_id='outbox:'||e.event_id
        WHERE e.event_type=ANY(%s) AND e.event_sequence>=%s
          AND o.source='live_web' AND o.source_dataset='foody_public_ordering_v1'
          AND e.payload->'order'->>'order_id'=o.order_id
          AND e.payload->'order'->>'restaurant_id'=o.restaurant_id
          AND e.payload->'order'->>'source_dataset'=o.source_dataset"""
        + predicate + " ORDER BY e.event_sequence LIMIT 100",
        (list(KINDS), floor, list(event_ids)) if event_ids is not None else (list(KINDS), floor),
    ).fetchall()
    if event_ids is not None and {row[0] for row in rows} != set(event_ids):
        raise ValueError("Selected Sales events are outside the approved scope")
    return rows


def publish_sales():
    from src.ordering.event_export import export_pending

    with connection() as conn:
        ids = [row[0] for row in eligible_events(conn)]
        result = export_pending(conn, event_ids=ids, limit=100) if ids else {"status": "IDLE", "published": 0}
    if result["status"] in {"FAILED", "DISABLED"}:
        raise RuntimeError("Scoped Sales publication failed; retry uses the same keys")
    return {**result, "event_ids": ids}


def ingest_sales(event_ids):
    from src.cloud_incremental import (
        DATABASE,
        RAW_SCHEMA,
        load_incremental_events,
        snowflake_connection,
    )

    if not event_ids:
        return {"status": "IDLE", "event_ids": [], "groups": []}
    if len(event_ids) > 100 or len(set(event_ids)) != len(event_ids):
        raise ValueError("Invalid Sales batch")
    with connection() as conn:
        conn.execute("SET TRANSACTION READ ONLY")
        rows = eligible_events(conn, event_ids)
        if conn.execute("SELECT count(*) FROM online_event_outbox WHERE event_id=ANY(%s) AND published_at IS NOT NULL", (list(event_ids),)).fetchone()[0] != len(rows):
            raise ValueError("Sales batch contains unpublished events")
    latest = {}
    for _, seq, payload in rows:
        order = payload["order"]
        if seq > latest.get(order["order_id"], (0,))[0]:
            latest[order["order_id"]] = (seq, order)
    cloud = snowflake_connection()
    try:
        q = cloud.cursor()
        for oid in latest:
            q.execute(f"SELECT SOURCE,SOURCE_DATASET FROM {DATABASE}.{RAW_SCHEMA}.ORDERS WHERE ORDER_ID=%s", (oid,))
            prior = q.fetchall()
            if len(prior) > 1 or (prior and prior[0] != ("live_web", "foody_public_ordering_v1")):
                raise ValueError("Sales ID collides with unrelated historical data")
    finally:
        cloud.close()
    result = load_incremental_events(event_ids=event_ids)
    restaurants = sorted({str(order["restaurant_id"]) for _, order in latest.values()})
    with connection() as conn:
        names = conn.execute(
            "SELECT restaurant_id,restaurant_name FROM dim_sales_restaurant WHERE restaurant_id=ANY(%s)",
            (restaurants,),
        ).fetchall()
    cloud = snowflake_connection()
    backfill_restaurant_names(cloud, f"{DATABASE}.{RAW_SCHEMA}.ORDERS", names)
    groups = []
    try:
        q = cloud.cursor()
        for oid, (seq, order) in latest.items():
            q.execute(f"SELECT RESTAURANT_ID,ORDER_STATUS,TOTAL_AMOUNT,LAST_EVENT_SEQUENCE FROM {DATABASE}.{RAW_SCHEMA}.ORDERS WHERE ORDER_ID=%s", (oid,))
            actual = q.fetchall()
            if len(actual) != 1 or str(actual[0][0]) != order["restaurant_id"] or actual[0][3] < seq:
                raise ValueError("Selected Sales event did not materialize correctly")
            if actual[0][3] == seq and (actual[0][1] != order["order_status"] or str(actual[0][2]) != str(order["total_amount"])):
                from decimal import Decimal

                if actual[0][1] != order["order_status"] or Decimal(str(actual[0][2])) != Decimal(str(order["total_amount"])):
                    raise ValueError("Sales status/amount differs from the selected event")
            day = datetime.strptime(str(order["date_key"]), "%Y%m%d").date().isoformat()
            restaurant = str(order["restaurant_id"])
            if not restaurant.isdigit():
                raise ValueError("Invalid Sales restaurant identifier")
            group = {"date": day, "restaurant_id": restaurant}
            if group not in groups:
                groups.append(group)
    finally:
        cloud.close()
    return {**result, "event_ids": event_ids, "groups": groups}


def backfill_restaurant_names(cloud, table, names):
    cursor = cloud.cursor()
    for restaurant_id, name in names:
        if name:
            cursor.execute(
                f"UPDATE {table} SET RESTAURANT_NAME=%s WHERE RESTAURANT_ID=%s AND RESTAURANT_NAME IS NULL",
                (name, str(restaurant_id)),
            )
    cloud.commit()


def run_dbt(models, variables=None):
    project = "/app/dbt_foody/foody_analytics"
    venv = "/home/airflow/dbt-venv/bin/python"
    python = os.getenv("FOODY_DBT_PYTHON") or (venv if os.path.exists(venv) else sys.executable)
    args = [python, "-m", "scripts.run_restricted_dbt", "build", "--project-dir", project,
            "--profiles-dir", project, "--target", "prod", "--select", *models]
    if variables:
        args += ["--vars", json.dumps(variables)]
    return subprocess.run(args, capture_output=True, text=True, timeout=240, cwd="/app")


def refresh_marts(batch):
    from src.ordering.snowflake_sync import _record

    if not batch["event_ids"]:
        return {"status": "IDLE", "returncode": 0}
    result = run_dbt(SALES_MODELS, {"foody_live_sales_groups": batch["groups"]})
    if result.returncode:
        print(result.stdout[-4000:])
        raise RuntimeError("Scoped Sales dbt build failed; event receipts remain unacknowledged")
    with connection() as conn:
        eligible_events(conn, batch["event_ids"])
        for eid in batch["event_ids"]:
            _record(conn, "order", "outbox:" + eid, "SYNCED")
    return {"status": "SUCCESS", "returncode": 0, "groups": batch["groups"]}
