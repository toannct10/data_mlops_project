"""Adapt the teammate's original visual assets to canonical Ordering state/API."""

import base64
from pathlib import Path


def cover_uri(restaurant_id):
    folder = {"2642": "chickenplus", "1803": "aztea", "145": "starbucks"}[str(restaurant_id)]
    path = Path("app/assets/ordering") / folder / "cover.jpg"
    return (
        "data:image/jpeg;base64," + base64.b64encode(path.read_bytes()).decode()
        if path.exists()
        else None
    )


def stepper_html(key, quantity):
    """Rolling quantity markup adapted from the teammate UI source/app.py (MIT UI #018)."""
    tens, ones = divmod(quantity, 10)
    digits = "".join(f"<span>{d}</span>" for d in range(10))
    return (
        f'<div class="u018" role="group" aria-label="Số lượng {quantity}">'
        f'<span class="u018-num" data-key="{key}" data-q="{quantity}" aria-label="{quantity} món">'
        f'<span class="u018-col" aria-hidden="true" style="transform:translateY({-tens * 34}px);width:{17 if tens else 0}px;opacity:{1 if tens else 0}">{digits}</span>'
        f'<span class="u018-col" aria-hidden="true" style="transform:translateY({-ones * 34}px);width:17px">{digits}</span></span></div>'
    )


LAYOUT = """<style>
[class*="st-key-hiddengo"]{position:absolute;left:-9999px;top:0;width:1px;height:1px;overflow:hidden}
[data-testid="stImage"] img{aspect-ratio:1/1;object-fit:cover;border-radius:16px}
.st-key-cart_panel{padding:16px;border-radius:18px}
[class*="st-key-stp_"] [data-testid="stHorizontalBlock"]{flex-wrap:nowrap!important;gap:4px!important;align-items:center!important}
[class*="st-key-stp_"] [data-testid="stColumn"]{width:auto!important;min-width:0!important;flex:1 1 0!important}
[class*="st-key-stp_"] button{width:40px!important;min-height:40px!important;padding:0!important}
[class*="st-key-stp_"] [data-testid="stColumn"]:last-child button{width:56px!important}
.line-subtotal{display:flex;justify-content:space-between;font-variant-numeric:tabular-nums;margin:0 0 18px}
@media(max-width:760px){.st-key-lampbox{right:4px;transform:scale(.8);transform-origin:top right}
[class*="st-key-stp_"] [data-testid="stColumn"]{flex:1 1 0!important;width:auto!important}}
</style>"""
