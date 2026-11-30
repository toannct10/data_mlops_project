"""Local, persisted progression for newly marked public orders only.

No GET writes, external scheduler, models or cloud clients. Existing orders are
never enrolled. PostgreSQL row locks and the canonical transition function keep
history/outbox atomic across concurrent workers, polling and operator actions.
"""

import logging
from threading import Event, Thread

from src.ordering.menu import LIVE_IDS
from src.ordering.service import NEXT, change_status
from src.security.public_ordering import enabled

DATASET = "foody_public_ordering_v1"
STATES = ("PENDING", "PREPARING", "DELIVERING", "DELIVERED")
STEP_SECONDS = 15


def due_transitions(status, created_at, now):
    if status not in NEXT or not created_at or not created_at.tzinfo or not now.tzinfo:
        return ()
    target = min(3, max(0, int((now - created_at).total_seconds() // STEP_SECONDS)))
    current = STATES.index(status)
    return STATES[current + 1:target + 1]


def run_once(connect):
    with connect() as conn:
        conn.execute("SET LOCAL statement_timeout='3s'")
        rows = conn.execute(
            """SELECT order_id,order_status,created_at,CURRENT_TIMESTAMP
            FROM fact_order WHERE source='live_web' AND source_dataset=%s
              AND restaurant_id=ANY(%s)
              AND order_id >= 'LIVE-IDEM-' AND order_id < 'LIVE-IDEM.'
              AND ((order_status='PENDING' AND created_at <= now()-interval '15 seconds')
                OR (order_status='PREPARING' AND created_at <= now()-interval '30 seconds')
                OR (order_status='DELIVERING' AND created_at <= now()-interval '45 seconds'))
            ORDER BY order_id LIMIT 20 FOR UPDATE SKIP LOCKED""",
            (DATASET, list(LIVE_IDS)),
        ).fetchall()
        count = 0
        for order_id, status, created, now in rows:
            for after in due_transitions(status, created, now):
                result = change_status(conn, order_id, expected_status=status, now=now)
                assert result["status"] == after
                status = after
                count += 1
        return count


def start_worker():
    stop = Event()
    if not enabled():
        return stop, None

    def work():
        import os

        import psycopg

        def connection():
            return psycopg.connect(os.environ["FOODY_DATABASE_URL"], connect_timeout=3)

        failed = False
        while not stop.wait(2):
            try:
                run_once(connection)
                failed = False
            except Exception as error:
                if not failed:
                    logging.getLogger(__name__).warning(
                        "Public order progression temporarily unavailable (%s)", type(error).__name__
                    )
                failed = True

    thread = Thread(target=work, daemon=True, name="public-order-progression")
    thread.start()
    return stop, thread
