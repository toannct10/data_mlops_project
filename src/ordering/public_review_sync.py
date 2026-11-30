"""Operational PostgreSQL feedback + the existing transactional outbox.

No cloud client or ML dataset writer. The caller's PostgreSQL transaction owns
both inserts. SQLite is read only for explicit legacy recovery/cutover.
"""

import hashlib
import json
from datetime import UTC, datetime
from uuid import NAMESPACE_URL, uuid5

from fastapi import HTTPException

from src.ordering.demo_progression import DATASET
from src.ordering.public_reviews import DemoReview


def review_identity(order_id):
    return "public_review_" + hashlib.sha256(order_id.encode()).hexdigest()


def event_identity(review_id):
    return str(uuid5(NAMESPACE_URL, "foody-public-review-v1:" + review_id))


def payload_digest(review):
    return hashlib.sha256(json.dumps(review.model_dump(), sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _record(row):
    return {"review_id": row[0], "order_id": row[1], "restaurant_id": row[2], "rating": row[3],
            "aspects": row[4], "comment": row[5], "submitted_at": row[6].astimezone(UTC).isoformat(),
            "payload_sha256": row[7], "event_id": row[8], "stored": True,
            "source_dataset": DATASET, "restaurant_name": row[9], "sync": "OUTBOX_PENDING_OR_PUBLISHED"}


def read_pg_review(conn, order_id):
    row = conn.execute("""SELECT review_id,order_id,restaurant_id,rating,customer_aspect_ratings,
        review_text,created_at,payload_sha256,event_id,restaurant_name FROM public_ordering_review WHERE order_id=%s""",
        (order_id,)).fetchone()
    return _record(row) if row else None


def event_payload(record, restaurant_name):
    stamp = datetime.fromisoformat(record["submitted_at"].replace("Z", "+00:00"))
    from src.ordering.service import VIETNAM

    return {"review": {
        "review_id": record["review_id"], "order_id": record["order_id"],
        "restaurant_id": record["restaurant_id"], "restaurant_name": restaurant_name,
        "date_key": int(stamp.astimezone(VIETNAM).strftime("%Y%m%d")),
        "rating": record["rating"], "review_text": record["comment"],
        "created_at": record["submitted_at"], "review_timestamp": record["submitted_at"],
        "source": "live_web", "source_dataset": DATASET,
        "source_order_id": record["order_id"], "source_row_sha256": record["payload_sha256"],
        "predicted_sentiment": None, "predicted_aspects": [], "overall_sentiment": None,
        "absa_model_version": None, "relevance_label": None, "aspect_status": "NOT_ANALYZED",
        "customer_aspect_ratings": record["aspects"],
    }, "aspects": []}


def ensure_outbox(conn, record, restaurant_name):
    from psycopg.types.json import Jsonb

    payload = event_payload(record, restaurant_name)
    conn.execute("""INSERT INTO online_event_outbox(event_id,event_type,entity_id,restaurant_id,event_timestamp,payload)
        VALUES (%s,'REVIEW_SUBMITTED',%s,%s,%s,%s) ON CONFLICT(event_id) DO NOTHING""",
        (record["event_id"], record["review_id"], record["restaurant_id"], record["submitted_at"], Jsonb(payload)))
    existing = conn.execute("SELECT event_type,entity_id,restaurant_id,payload FROM online_event_outbox WHERE event_id=%s",
                            (record["event_id"],)).fetchone()
    if not existing or existing != ("REVIEW_SUBMITTED", record["review_id"], record["restaurant_id"], payload):
        raise ValueError("Immutable public review event collision")


def save_pg_review(conn, order_id, review, *, submitted_at=None):
    from psycopg.types.json import Jsonb

    # Lock the canonical parent: reject historical/unmarked/non-delivered orders.
    parent = conn.execute("""SELECT o.restaurant_id,o.source,o.source_dataset,o.order_status,r.restaurant_name
        FROM fact_order o JOIN dim_sales_restaurant r USING(restaurant_id)
        WHERE o.order_id=%s FOR UPDATE OF o""", (order_id,)).fetchone()
    if not parent or parent[1:4] != ("live_web", DATASET, "DELIVERED"):
        raise HTTPException(409, "Chỉ lưu đánh giá cho đơn public đã giao đúng phạm vi.")
    stamp = datetime.fromisoformat(submitted_at.replace("Z", "+00:00")) if submitted_at else datetime.now(UTC)
    if stamp.tzinfo is None:
        raise ValueError("Review timestamp must carry its original timezone")
    rid = review_identity(order_id)
    inserted = conn.execute("""INSERT INTO public_ordering_review
        (review_id,order_id,restaurant_id,rating,customer_aspect_ratings,review_text,created_at,source_dataset,payload_sha256,event_id,restaurant_name)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(order_id) DO NOTHING""",
        (rid, order_id, parent[0], review.rating, Jsonb(review.aspects.model_dump()), review.comment,
         stamp, DATASET, payload_digest(review), event_identity(rid), str(parent[4] or parent[0]))).rowcount
    record = read_pg_review(conn, order_id)
    if record["review_id"] != rid or record["restaurant_id"] != parent[0]:
        raise ValueError("Persisted review identity no longer matches its parent")
    if record["payload_sha256"] != payload_digest(review):
        raise HTTPException(409, "Đơn hàng đã có đánh giá được lưu; không ghi đè.")
    ensure_outbox(conn, record, record["restaurant_name"])
    return {**record, "idempotent_replay": not bool(inserted)}


def legacy_rows(path):
    import sqlite3

    if not path.exists():
        return []
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as conn:
        rows = conn.execute("SELECT order_id,rating,aspects_json,comment,submitted_at,payload_sha256 FROM demo_reviews ORDER BY order_id").fetchall()
    result = []
    for oid, rating, aspects, comment, stamp, digest in rows:
        body = DemoReview(rating=rating, aspects=json.loads(aspects), comment=comment)
        if payload_digest(body) != digest:
            raise ValueError("Legacy review payload hash differs; no recovery performed")
        result.append((oid, body, stamp))
    return result


def list_demo_feedback(conn, restaurant_id, start, end, limit=20):
    if conn.execute("SELECT to_regclass('public.public_ordering_review')").fetchone()[0] is None:
        return []
    cursor = conn.execute("""SELECT review_id,order_id,rating,review_text,customer_aspect_ratings,created_at
        FROM public_ordering_review WHERE restaurant_id=%s
        AND (created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::date BETWEEN %s AND %s
        ORDER BY created_at DESC LIMIT %s""", (str(restaurant_id), start, end, min(100, max(1, limit))))
    return [dict(zip((c.name for c in cursor.description), row, strict=True)) for row in cursor.fetchall()]
