"""Review-only orchestration of the existing outbox publisher and RAW loader.

Airflow owns scheduling/retries. A committed S3 PUT is not RAW acceptance;
the existing local sync marker is acknowledged only after RAW/STAGING checks.
"""

from src.warehouse.loader import connection


def eligible_events(conn, event_ids=None):
    selection = " AND e.event_id=ANY(%s)" if event_ids is not None else " AND COALESCE(s.cloud_status,'')<>'SYNCED'"
    rows = conn.execute(
        """SELECT e.event_id,r.review_id,r.restaurant_id,r.rating,r.review_text,r.payload_sha256
        FROM public_ordering_review r
        JOIN online_event_outbox e ON e.event_id=r.event_id AND e.entity_id=r.review_id
        JOIN fact_order o ON o.order_id=r.order_id
        LEFT JOIN live_sync_state s ON s.entity_type='review' AND s.entity_id=r.review_id
        WHERE e.event_type='REVIEW_SUBMITTED' AND e.restaurant_id=r.restaurant_id
          AND o.restaurant_id=r.restaurant_id AND o.source='live_web'
          AND o.order_status='DELIVERED' AND o.source_dataset='foody_public_ordering_v1'
          AND r.source_dataset='foody_public_ordering_v1'
          AND e.payload->'review'->>'source_row_sha256'=r.payload_sha256"""
        + selection + " ORDER BY e.event_sequence LIMIT 100",
        (list(event_ids),) if event_ids is not None else (),
    ).fetchall()
    if event_ids is not None and {r[0] for r in rows} != set(event_ids):
        raise ValueError("Selected review batch is no longer eligible")
    return rows


def publish_reviews():
    from src.ordering.event_export import export_pending

    with connection() as conn:
        selected = [r[0] for r in eligible_events(conn)]
        result = export_pending(conn, event_ids=selected, limit=100) if selected else {"status": "IDLE", "published": 0}
    # The context commits publication/attempt accounting before Airflow retries.
    if result["status"] in {"FAILED", "DISABLED"}:
        raise RuntimeError("Review publication unavailable; retry preserves immutable IDs")
    return {**result, "event_ids": selected}


def ingest_reviews(event_ids):
    from src.cloud_incremental import (
        DATABASE,
        RAW_SCHEMA,
        load_incremental_events,
        snowflake_connection,
    )

    if not event_ids:
        return {"status": "IDLE", "s3_events": 0}
    if len(set(event_ids)) != len(event_ids) or len(event_ids) > 100:
        raise ValueError("Invalid selected review batch")
    with connection() as conn:
        conn.execute("SET TRANSACTION READ ONLY")
        rows = eligible_events(conn, event_ids)
        published = conn.execute(
            "SELECT count(*) FROM online_event_outbox WHERE event_id=ANY(%s) AND published_at IS NOT NULL",
            (list(event_ids),),
        ).fetchone()[0]
        if published != len(rows):
            raise ValueError("Review batch has unpublished events")
    result = load_incremental_events(event_ids=event_ids)
    cloud = snowflake_connection()
    try:
        cur = cloud.cursor()
        for eid, rid, restaurant, rating, text, digest in rows:
            cur.execute(f"SELECT RESTAURANT_ID,RATING,REVIEW_TEXT,SOURCE_ROW_SHA256 FROM {DATABASE}.{RAW_SCHEMA}.REVIEWS WHERE REVIEW_ID=%s", (rid,))
            actual = cur.fetchall()
            if len(actual) != 1 or tuple(actual[0]) != (restaurant, rating, text, digest):
                raise ValueError("RAW review content/identity differs from committed feedback")
            cur.execute(f"SELECT COUNT(*) FROM {DATABASE}.STAGING.STG_REVIEWS WHERE REVIEW_ID=%s", (rid,))
            if cur.fetchone()[0] != 1:
                raise ValueError("Review is not visible exactly once in STAGING")
            cur.execute(f"SELECT COUNT(*) FROM {DATABASE}.{RAW_SCHEMA}.EVENT_INGEST_AUDIT WHERE EVENT_ID=%s AND EVENT_TYPE='REVIEW_SUBMITTED'", (eid,))
            if cur.fetchone()[0] != 1:
                raise ValueError("Review ingestion audit missing")
    finally:
        cloud.close()
    return {**result, "review_ids": [rid for _, rid, *_ in rows]}


def refresh_marts(batch):
    """Rebuild the review summaries, then acknowledge; a failure keeps events eligible."""
    from src.ordering.sales_automation import run_dbt
    from src.ordering.snowflake_sync import _record

    ids = batch.get("review_ids") or []
    if not ids:
        return {"status": "IDLE", "returncode": 0}
    result = run_dbt(("stg_reviews", "mart_restaurant_performance", "mart_cross_analysis"))
    if result.returncode:
        print(result.stdout[-4000:])
        raise RuntimeError("Review dbt build failed; reviews remain unacknowledged")
    with connection() as conn:
        for review_id in ids:
            _record(conn, "review", review_id, "SYNCED")
    return {"status": "SUCCESS", "returncode": 0, "reviews": len(ids)}
