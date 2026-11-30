# Drag-and-snap carousel ported from Lucian UX/UI Prompt #339 (MIT License (c) 2026 Seokwoooo)
# Biến thể: thẻ đang chọn nằm giữa, hai thẻ bên lùi lại (thu nhỏ + mờ + blur nhẹ).
import json

import streamlit.components.v1 as components

DARK_STYLE = """<style>
html,body{color:#f1ece2}
.u339-hd button{background:#1c1f27;color:#f1ece2;box-shadow:inset 0 0 0 1px rgba(255,255,255,.14)}
.u339-cd{background:#1c1f27;box-shadow:0 0 0 1px rgba(255,255,255,.1),0 12px 24px -16px rgba(0,0,0,.7)}
.u339-cd.on{box-shadow:0 0 0 2px #5fd39a,0 22px 36px -18px rgba(95,211,154,.4)}
.u339-mt small{color:#9aa3a0}
.u339-live{background:rgba(46,204,113,.16);color:#5fd39a}
.u339-go{background:#262a34;color:#5fd39a}
.u339-cd.on .u339-go{background:#1f6b4a;color:#fff}
.u339-pg{background:rgba(255,255,255,.12)}
.u339-pg i{background:#f1ece2}
.u339-hd button:focus-visible,.u339-tr:focus-visible,.u339-cd:focus-visible{outline-color:#5fd39a}
</style>"""

HTML = """
<!doctype html><html><head><meta charset="utf-8"><style>
*{box-sizing:border-box}
html,body{margin:0;background:transparent;font-family:"Segoe UI",system-ui,-apple-system,"Noto Sans",sans-serif;color:#1d2b24;-webkit-font-smoothing:antialiased;overflow-x:hidden}
.u339{position:relative;width:100%}
.u339-hd{display:flex;align-items:center;gap:6px;height:44px;padding:0 4px}
.u339-hd b{margin-right:auto;font-size:18px;font-weight:900;letter-spacing:-.02em}
.u339-hd button{width:34px;height:34px;border:0;border-radius:50%;background:#fff;box-shadow:inset 0 0 0 1px rgba(29,43,36,.12);color:#1d2b24;display:grid;place-items:center;cursor:pointer;transition:opacity .2s,transform .15s}
.u339-hd button:active{transform:scale(.92)}
.u339-hd button:disabled{opacity:.35;cursor:default}
.u339-hd button svg{width:15px;height:15px}
.u339-hd button:focus-visible,.u339-tr:focus-visible,.u339-cd:focus-visible{outline:2px solid #1f6b4a;outline-offset:2px}
.u339-tr{position:relative;overflow:hidden;cursor:grab;touch-action:pan-y;user-select:none;-webkit-user-select:none;padding:14px 0 18px}
.u339-tr.is-drag{cursor:grabbing}
.u339-rw{display:flex;gap:16px;padding:0 4px;will-change:transform}
.u339-cd{flex:none;width:320px;border-radius:20px;background:#fff;box-shadow:0 0 0 1px rgba(29,43,36,.09),0 12px 24px -16px rgba(0,0,0,.3);overflow:hidden;transform-origin:50% 55%;will-change:transform,opacity,filter;transition:box-shadow .3s}
.u339-cd.on{box-shadow:0 0 0 2px #1f6b4a,0 22px 36px -18px rgba(31,107,74,.55)}
.u339-th{width:100%;aspect-ratio:1/1;display:grid;place-items:center;font-size:84px;background-size:cover;background-position:center}
.u339-mt{padding:12px 14px 14px}
.u339-mt b{display:block;font-size:16px;font-weight:800;line-height:1.3;min-height:41px}
.u339-mt small{display:block;margin-top:4px;font-size:12.5px;color:#7b867f}
.u339-live{display:inline-block;background:#dff2e6;color:#1f6b4a;font-size:11px;font-weight:700;padding:3px 10px;border-radius:99px;margin-bottom:8px}
.u339-go{display:block;margin-top:10px;padding:10px;border-radius:12px;background:#f1f6f3;color:#1f6b4a;font-weight:700;font-size:14px;text-align:center;transition:background .3s,color .3s}
.u339-cd.on .u339-go{background:#1f6b4a;color:#fff}
.u339-pg{height:4px;border-radius:2px;background:rgba(29,43,36,.1);overflow:hidden;margin:0 4px}
.u339-pg i{display:block;height:100%;border-radius:2px;background:#1d2b24;transition:width .3s}
@media (prefers-reduced-motion:reduce){*{animation-duration:.001ms!important;transition-duration:.001ms!important}}
</style>__DARK__</head><body>
<div class="u339">
  <div class="u339-hd"><b>__TITLE__</b>
    <button type="button" class="u339-pv" aria-label="Quán trước"><svg viewBox="0 0 14 14" aria-hidden="true"><path d="M9 2.5L4.5 7 9 11.5" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
    <button type="button" class="u339-nx" aria-label="Quán sau"><svg viewBox="0 0 14 14" aria-hidden="true"><path d="M5 2.5L9.5 7 5 11.5" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
  </div>
  <div class="u339-tr" tabindex="0" role="region" aria-roledescription="carousel" aria-label="Danh sách nhà hàng, kéo ngang để xem"><div class="u339-rw"></div></div>
  <div class="u339-pg" aria-hidden="true"><i></i></div>
</div>
<script>
(function () {
  var P = window.parent, D = document, DATA = __DATA__, AUTO = __AUTO__;
  var root = D.querySelector('.u339'), tr = root.querySelector('.u339-tr'), rw = root.querySelector('.u339-rw');
  var pv = root.querySelector('.u339-pv'), nx = root.querySelector('.u339-nx'), bar = root.querySelector('.u339-pg i');
  var rm = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var N = DATA.length, GAP = 16, CW = 320, STEP = CW + GAP, PAD = 4;
  var SIDE_SCALE = 0.84, SIDE_FADE = 0.55, SIDE_BLUR = 2.5;
  var x = 0, idx = 0, tw = 0, drag = null, hover = false, focus = false, timer = 0, cards = [];

  function abs(u) { return u && u.charAt(0) === '/' ? P.location.origin + u : u; }
  function open(id) { var b = P.document.querySelector('.st-key-go' + id + ' button'); if (b) b.click(); }
  DATA.forEach(function (r) {
    var d = D.createElement('div'); d.className = 'u339-cd'; d.tabIndex = 0; d.setAttribute('role', 'link');
    d.setAttribute('aria-label', r.name);
    var th = D.createElement('div'); th.className = 'u339-th';
    if (r.img) { th.style.backgroundImage = 'url("' + abs(r.img) + '")'; }
    else { th.style.background = 'linear-gradient(135deg,' + r.bg + ')'; th.textContent = r.emoji; }
    var mt = D.createElement('div'); mt.className = 'u339-mt';
    mt.innerHTML = '<span class="u339-live">● LIVE</span><b></b><small class="t"></small><small class="c"></small><span class="u339-go">Xem thực đơn →</span>';
    mt.querySelector('b').textContent = r.name; mt.querySelector('.t').textContent = r.tags; mt.querySelector('.c').textContent = r.count + ' món trong thực đơn';
    d.appendChild(th); d.appendChild(mt); rw.appendChild(d); cards.push(d);
    d.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(r.id); } });
  });

  function vw() { return tr.clientWidth; }
  function xFor(i) { return PAD + i * STEP + CW / 2 - vw() / 2; }
  function minX() { return xFor(0); }
  function maxX() { return xFor(N - 1); }
  function paintX() {
    rw.style.transform = 'translateX(' + (-x).toFixed(1) + 'px)';
    var mid = vw() / 2;
    cards.forEach(function (c, i) {
      var dist = Math.abs(PAD + i * STEP + CW / 2 - x - mid), t = Math.min(1, dist / STEP);
      c.style.transform = 'scale(' + (1 - (1 - SIDE_SCALE) * t).toFixed(3) + ')';
      c.style.opacity = (1 - SIDE_FADE * t).toFixed(3);
      c.style.filter = t > 0.02 ? 'blur(' + (SIDE_BLUR * t).toFixed(2) + 'px)' : 'none';
    });
  }
  function paintState() {
    pv.disabled = idx <= 0; nx.disabled = idx >= N - 1;
    bar.style.width = ((idx + 1) / N * 100) + '%';
    cards.forEach(function (c, i) { c.classList.toggle('on', i === idx); if (i === idx) c.setAttribute('aria-current', 'true'); else c.removeAttribute('aria-current'); });
  }
  function glide(to) {
    to = Math.max(minX(), Math.min(maxX(), to)); cancelAnimationFrame(tw);
    if (rm) { x = to; paintX(); return; }
    var from = x, t0 = performance.now(), d = Math.min(650, 260 + Math.abs(to - from) * 0.9);
    (function f(now) { var k = Math.min(1, (now - t0) / d), e = 1 - Math.pow(1 - k, 3); x = from + (to - from) * e; paintX(); if (k < 1) tw = requestAnimationFrame(f); })(t0);
  }
  function go(i) { idx = Math.max(0, Math.min(N - 1, i)); paintState(); glide(xFor(idx)); }
  function schedule() {
    clearInterval(timer);
    if (!AUTO || rm || N < 2) return;
    timer = setInterval(function () { if (hover || focus || drag || D.hidden) return; go((idx + 1) % N); }, 5000);
  }

  tr.addEventListener('pointerdown', function (e) {
    cancelAnimationFrame(tw);
    drag = { sx: e.clientX, x0: x, moved: false, h: [[performance.now(), e.clientX]] };
    tr.classList.add('is-drag'); try { tr.setPointerCapture(e.pointerId); } catch (er) {}
  });
  tr.addEventListener('pointermove', function (e) {
    if (!drag) return;
    var d = drag.sx - e.clientX; if (Math.abs(d) > 6) drag.moved = true;
    var nxv = drag.x0 + d, lo = minX(), hi = maxX();
    if (nxv < lo) nxv = lo + (nxv - lo) / 3; else if (nxv > hi) nxv = hi + (nxv - hi) / 3;
    x = nxv; paintX(); drag.h.push([performance.now(), e.clientX]); if (drag.h.length > 6) drag.h.shift();
  });
  function up(e) {
    if (!drag) return;
    var h = drag.h, a = h[0], b = h[h.length - 1], dt = (b[0] - a[0]) / 1000, v = dt > 0.01 ? -(b[1] - a[1]) / dt : 0;
    var moved = drag.moved; drag = null; tr.classList.remove('is-drag');
    if (!moved && e && e.type === 'pointerup') {
      var el = D.elementFromPoint(e.clientX, e.clientY), card = el && el.closest('.u339-cd');
      if (card) {
        var i = cards.indexOf(card);
        if (i === idx) { open(DATA[i].id); return; }
        if (i > -1) { go(i); schedule(); return; }
      }
    }
    v = Math.max(-1800, Math.min(1800, v));
    go(Math.round((x + v * 0.28 - xFor(0)) / STEP)); schedule();
  }
  tr.addEventListener('pointerup', up); tr.addEventListener('pointercancel', up);
  pv.addEventListener('click', function () { go(idx - 1); schedule(); });
  nx.addEventListener('click', function () { go(idx + 1); schedule(); });
  tr.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowRight') { e.preventDefault(); nx.click(); }
    if (e.key === 'ArrowLeft') { e.preventDefault(); pv.click(); }
  });
  root.addEventListener('mouseenter', function () { hover = true; });
  root.addEventListener('mouseleave', function () { hover = false; });
  root.addEventListener('focusin', function () { focus = true; });
  root.addEventListener('focusout', function () { focus = false; });
  window.addEventListener('resize', function () { x = xFor(idx); paintX(); });
  x = xFor(0); paintState(); paintX(); schedule();
})();
</script></body></html>
"""


def restaurant_carousel(items, title="Nhà hàng nổi bật", auto=True, height=620, dark=False):
    data = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
    html = (HTML.replace("__DATA__", data).replace("__TITLE__", title).replace("__AUTO__", "true" if auto else "false")
            .replace("__DARK__", DARK_STYLE if dark else ""))
    components.html(html, height=height)
