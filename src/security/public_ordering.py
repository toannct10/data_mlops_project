"""Fail-closed controls for an invited, single-process public demo.

Limits are global per worker (not trusted proxy/IP headers). Multiple workers
require a shared limiter before opening this demo to the internet.
"""

import os
import secrets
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


def require_invitation(supplied, idempotency_key):
    expected = os.getenv("FOODY_PUBLIC_ORDERING_CODE", "")
    operator = os.getenv("FOODY_ORDERING_OPERATOR_TOKEN", "")
    if len(expected) < 16 or secrets.compare_digest(expected.encode(), operator.encode()):
        raise HTTPException(503, "Đặt đơn public chưa được mở; vui lòng liên hệ người trình diễn.")
    if not secrets.compare_digest((supplied or "").encode(), expected.encode()):
        raise HTTPException(403, "Cần mã mời demo hợp lệ để đặt đơn.")
    if not idempotency_key:
        raise HTTPException(400, "Thiếu khóa chống trùng đơn.")
