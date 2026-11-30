# Pull cord light, ported from Lucian UX/UI Prompt #465 (MIT License (c) 2026 Seokwoooo)
from pathlib import Path

import streamlit.components.v1 as components

_comp = components.declare_component("foody_lamp", path=str(Path(__file__).parent / "components" / "lamp"))


def theme_lamp(on, key="lamp"):
    """on=True: đèn sáng = giao diện sáng. Trả về dict(on, n) khi người dùng kéo dây, ngược lại None."""
    return _comp(on=on, key=key, default=None)
