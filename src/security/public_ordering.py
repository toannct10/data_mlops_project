"""Controls for the single-process public demo. Who may open it is decided in front of it
(web password on the cloud deployment, loopback ports locally).

Limits are global per worker (not trusted proxy/IP headers). Multiple workers
require a shared limiter before opening this demo to the internet.
"""

import os
from collections import deque
from threading import Lock
from time import monotonic

from fastapi import HTTPException


def enabled():
    return os.getenv("FOODY_PUBLIC_ORDERING_DEMO", "false").lower() == "true"


class WindowLimit:
    def __init__(self, count, seconds=60):
        self.count, self.seconds = count, seconds
        self.events = deque()
        self.lock = Lock()

    def allow(self):
        with self.lock:
            now = monotonic()
            while self.events and self.events[0] <= now - self.seconds:
                self.events.popleft()
            if len(self.events) >= self.count:
                return False
            self.events.append(now)
            return True


read_limit = WindowLimit(600)
write_limit = WindowLimit(10)


def require_order_key(idempotency_key):
    if not idempotency_key:
        raise HTTPException(400, "Thiếu khóa chống trùng đơn.")
