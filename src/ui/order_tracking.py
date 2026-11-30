"""Display-only order identifiers and progress; canonical IDs/statuses stay untouched."""

import hashlib

STAGES = (
    ("PENDING", "Đã đặt đơn"),
    ("PREPARING", "Đang chuẩn bị"),
    ("DELIVERING", "Đang giao"),
    ("DELIVERED", "Đã giao"),
)


def display_order_id(order_id):
    return "FD-" + hashlib.sha256(str(order_id).encode()).hexdigest()[:10].upper()


def progress_html(status):
    current = [key for key, _ in STAGES].index(status)
    items = []
    for i, (_, label) in enumerate(STAGES):
        state = "done" if i < current or status == "DELIVERED" else "current" if i == current else "next"
        note = {"done": "Đã xong", "current": "Hiện tại", "next": "Tiếp theo"}[state]
        marker = "✓" if state == "done" else str(i + 1)
        items.append(f'<li class="tracking-step {state}"><span class="step-marker" aria-hidden="true">{marker}</span>'
                     f'<div><strong>{label}</strong><small>{note}</small></div></li>')
    return (f'<div class="tracking-progress">Tiến trình · {current + 1}/4 bước</div>'
            '<ol class="tracking-steps" aria-label="Tiến trình đơn hàng">' + ''.join(items) + '</ol>')
