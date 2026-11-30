"""Bounded local PhoBERT worker; independent of persistence/outbox/cloud/ML facts."""

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
from functools import lru_cache
from pathlib import Path
from threading import Event, Thread
from time import time

CACHE = Path("state/live_review_analysis.sqlite3")
MODEL = Path("models/phobert_absa/absa.pt")


@lru_cache(maxsize=1)
def model_hash():
    with MODEL.open("rb") as f:
        value = hashlib.file_digest(f, "sha256").hexdigest()
    if value != "c4df8093f202deb83589b6884504f6cb9567ed6d6e62bd60a10845d46e2fef48":
        raise ValueError("Accepted PhoBERT checkpoint hash mismatch")
    return value


def database():
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(CACHE, timeout=5)
    c.execute("""CREATE TABLE IF NOT EXISTS predictions (
        review_id TEXT NOT NULL,model_hash TEXT NOT NULL,text_hash TEXT NOT NULL,
        status TEXT NOT NULL,attempts INTEGER NOT NULL DEFAULT 0,next_retry REAL NOT NULL DEFAULT 0,
        result TEXT,error_category TEXT,PRIMARY KEY(review_id,model_hash))""")
    return c


def read_analysis(review_id):
    if not CACHE.exists():
        return {
            "status": "PENDING"
            if os.getenv("FOODY_PUBLIC_REVIEW_ANALYSIS_ENABLED") == "true" and MODEL.is_file()
            else "UNAVAILABLE"
        }
    try:
        with sqlite3.connect(CACHE.resolve().as_uri() + "?mode=ro", uri=True, timeout=2) as c:
            row = c.execute(
                "SELECT status,result FROM predictions WHERE review_id=? AND model_hash=?",
                (review_id, model_hash()),
            ).fetchone()
        return (
            {"status": row[0], "result": json.loads(row[1]) if row[1] else {}}
            if row
            else {"status": "PENDING" if os.getenv("FOODY_PUBLIC_REVIEW_ANALYSIS_ENABLED") == "true" else "UNAVAILABLE"}
        )
    except (OSError, ValueError, sqlite3.Error):
        return {"status": "UNAVAILABLE"}


def predict(text):
    # Pass only local inference settings, never operator/cloud credentials.
    env = {
        k: v
        for k, v in os.environ.items()
        if k in {"PATH", "PYTHONPATH", "SYSTEMROOT", "TEMP", "TMP", "LD_LIBRARY_PATH"}
    }
    env.update(
        HF_HUB_OFFLINE="1",
        TRANSFORMERS_OFFLINE="1",
        HF_HOME="/tmp/foody-phobert",
        OMP_NUM_THREADS="2",
    )
    result = subprocess.run(
        [sys.executable, "-B", "-m", __name__, "--predict"],
        input=json.dumps({"text": text}),
        text=True,
        capture_output=True,
        env=env,
        timeout=90,
    )
    if result.returncode:
        raise RuntimeError("PhoBERT subprocess unavailable")
    return json.loads(result.stdout)


def analyze_one(review_id, text, predictor=predict):
    digest = model_hash()
    text_hash = hashlib.sha256(text.encode()).hexdigest()
    now = time()
    with database() as c:
        old = c.execute(
            "SELECT status,attempts,next_retry,text_hash FROM predictions WHERE review_id=? AND model_hash=?",
            (review_id, digest),
        ).fetchone()
        if old and old[3] == text_hash and (old[0] == "SUCCESS" or old[1] >= 2 or old[2] > now):
            return False
        attempts = old[1] + 1 if old and old[3] == text_hash else 1
        c.execute(
            "INSERT OR REPLACE INTO predictions VALUES(?,?,?,?,?,?,?,?)",
            (review_id, digest, text_hash, "PENDING", attempts, now + 120, None, None),
        )
    try:
        result = predictor(text)
        status, error = "SUCCESS", None
    except Exception as e:
        result, status, error = {}, "FAILED", type(e).__name__
    with database() as c:
        c.execute(
            "UPDATE predictions SET status=?,result=?,error_category=? WHERE review_id=? AND model_hash=?",
            (status, json.dumps(result, ensure_ascii=False), error, review_id, digest),
        )
    return True


def start_worker():
    stop = Event()
    if os.getenv("FOODY_PUBLIC_REVIEW_ANALYSIS_ENABLED") != "true":
        return stop, None

    def work():
        from src.ui.recent_reviews import test_review_ids
        from src.warehouse.loader import connection

        while not stop.wait(15):
            try:
                with connection() as conn:
                    conn.execute("SET TRANSACTION READ ONLY")
                    conn.execute("SET LOCAL statement_timeout='3s'")
                    rows = conn.execute(
                        "SELECT review_id,review_text FROM public_ordering_review WHERE length(trim(review_text))>0 ORDER BY created_at DESC LIMIT 100"
                    ).fetchall()
                excluded = test_review_ids()
                for rid, text in rows:
                    if rid not in excluded and analyze_one(rid, text):
                        break  # One bounded job per cycle, no model on UI rerender.
            except Exception:
                continue  # Preserve checkout/cloud even if model/cache/DB is unavailable.

    thread = Thread(target=work, name="foody-phobert-review", daemon=True)
    thread.start()
    return stop, thread


if __name__ == "__main__" and "--predict" in sys.argv:
    import torch

    from src.foody.review_models.phobert_absa_adapter import PhoBERTABSAAdapter

    torch.set_num_threads(2)
    value = PhoBERTABSAAdapter().predict(json.loads(sys.stdin.read())["text"])
    print(
        json.dumps(
            {k: value[k] for k in ("aspects", "overall_sentiment", "aspect_status", "metadata")},
            ensure_ascii=False,
        )
    )
