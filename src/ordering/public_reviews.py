"""Private per-order capability and separate local demo-review persistence.

The legacy SQLite store stays read-only during an explicitly enabled PostgreSQL
cutover. Neither store writes ML facts or calls AI, index or cloud clients.
"""

import hashlib
import hmac
import json
import os
import sqlite3
from pathlib import Path

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from src.ordering.demo_progression import DATASET
from src.security.public_ordering import enabled


class Aspects(BaseModel):
    model_config = ConfigDict(extra="forbid")
    food: int | None = Field(default=None, ge=1, le=5, strict=True)
    service: int | None = Field(default=None, ge=1, le=5, strict=True)
    price: int | None = Field(default=None, ge=1, le=5, strict=True)
    packaging: int | None = Field(default=None, ge=1, le=5, strict=True)


class DemoReview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rating: int | None = Field(default=None, ge=1, le=5, strict=True)
    aspects: Aspects = Field(default_factory=Aspects)
    comment: str = Field(default="", max_length=1000)

    @field_validator("comment")
    @classmethod
    def clean_comment(cls, value):
        if any(ord(c) < 32 and c not in "\n\r\t" for c in value):
            raise ValueError("Nội dung có ký tự không hợp lệ")
        return value

    @model_validator(mode="after")
    def require_feedback(self):
        if self.rating is None and not self.comment.strip():
            raise ValueError("Vui lòng nhập nhận xét hoặc chọn điểm đánh giá")
        return self


def tracking_secret(order_id):
    key = os.getenv("FOODY_PUBLIC_TRACKING_KEY", "")
    if len(key) < 32:
        raise HTTPException(503, "Chưa cấu hình quyền theo dõi đơn hàng.")
    return "v1." + hmac.new(key.encode(), ("public-review-v1:" + order_id).encode(), hashlib.sha256).hexdigest()


def owned_delivered(order_id, supplied, connect):
    if not enabled() or not supplied:
        raise HTTPException(403, "Phiên này không có quyền đánh giá đơn hàng.")
    expected = tracking_secret(order_id)
    if not hmac.compare_digest(supplied.encode(), expected.encode()):
        raise HTTPException(403, "Phiên này không có quyền đánh giá đơn hàng.")
    with connect() as conn:
        conn.execute("SET TRANSACTION READ ONLY")
        row = conn.execute(
            "SELECT source,source_dataset,order_status FROM fact_order WHERE order_id=%s", (order_id,)
        ).fetchone()
    if not row or row[0] != "live_web" or row[1] != DATASET:
        raise HTTPException(403, "Đơn hàng không thuộc phạm vi đánh giá này.")
    if row[2] != "DELIVERED":
        raise HTTPException(409, "Chỉ có thể đánh giá đơn hàng đã giao.")


def _path():
    return Path(os.getenv("FOODY_PUBLIC_REVIEW_DB", "state/public_ordering_reviews.sqlite3"))


def _record(row):
    return {"order_id": row[0], "rating": row[1], "aspects": json.loads(row[2]),
            "comment": row[3], "submitted_at": row[4], "stored": True}


def read_review(order_id):
    if os.getenv("FOODY_PUBLIC_REVIEW_STORAGE", "sqlite") == "postgres":
        from src.ordering.public_review_sync import read_pg_review
        from src.warehouse.loader import connection

        with connection() as conn:
            record = read_pg_review(conn, order_id)
            if record:
                return record
    path = _path()
    if not path.exists():
        return None
    if path.is_symlink():
        raise OSError("Review storage is redirected")
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=5) as conn:
        row = conn.execute(
            "SELECT order_id,rating,aspects_json,comment,submitted_at FROM demo_reviews WHERE order_id=?",
            (order_id,),
        ).fetchone()
    return _record(row) if row else None


def save_review(order_id, review):
    if os.getenv("FOODY_PUBLIC_REVIEW_STORAGE", "sqlite") == "postgres":
        from src.ordering.public_review_sync import legacy_rows, payload_digest, save_pg_review
        from src.warehouse.loader import connection

        legacy = next((row for row in legacy_rows(_path()) if row[0] == order_id), None)
        if legacy and payload_digest(legacy[1]) != payload_digest(review):
            raise HTTPException(409, "Đơn hàng đã có đánh giá được lưu; không ghi đè.")
        with connection() as conn:
            return save_pg_review(conn, order_id, review, submitted_at=legacy[2] if legacy else None)
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise OSError("Review storage is redirected")
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(fd)
    except FileExistsError:
        pass
    payload = review.model_dump()
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    with sqlite3.connect(path, timeout=5) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS demo_reviews (
            order_id TEXT PRIMARY KEY, rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
            aspects_json TEXT NOT NULL, comment TEXT NOT NULL CHECK(length(comment)<=1000),
            payload_sha256 TEXT NOT NULL, submitted_at TEXT NOT NULL DEFAULT
            (strftime('%Y-%m-%dT%H:%M:%fZ','now')))""")
        inserted = conn.execute(
            """INSERT INTO demo_reviews(order_id,rating,aspects_json,comment,payload_sha256)
            VALUES (?,?,?,?,?) ON CONFLICT(order_id) DO NOTHING""",
            (order_id, review.rating, json.dumps(payload["aspects"]), review.comment, digest),
        ).rowcount
        row = conn.execute(
            "SELECT order_id,rating,aspects_json,comment,submitted_at,payload_sha256 FROM demo_reviews WHERE order_id=?",
            (order_id,),
        ).fetchone()
        if row[5] != digest:
            raise HTTPException(409, "Đơn hàng đã có đánh giá được lưu; không ghi đè.")
    return {**_record(row), "idempotent_replay": not bool(inserted)}
