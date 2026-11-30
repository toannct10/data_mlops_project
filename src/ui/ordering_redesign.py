"""Adapted teammate visual styles; ordering still uses the canonical API."""

CSS = """
<style>
#MainMenu, footer {visibility: hidden;}
[data-testid="stToolbar"], [data-testid="stDecoration"] {display: none;}
header[data-testid="stHeader"] {background: transparent; pointer-events: none;}
.stApp {transition: background-color .5s ease;}
.block-container {padding-top: 4.5rem; max-width: 1250px;}
.logo {font-size: 26px; font-weight: 800; color: #1f6b4a; line-height: 2.4rem; white-space: nowrap;}
.logo small {font-size: 13px; font-weight: 400; color: #7b867f;}
h1 {font-weight: 800 !important;}
.thumb {width: 100%; aspect-ratio: 1 / 1; border-radius: 16px; display: grid; place-items: center; font-size: 72px;}
.thumb.sm {font-size: 64px;}
.pic {display: block; width: 100%; aspect-ratio: 1 / 1; object-fit: cover; border-radius: 16px; background: #f1f6f3;}
.badge {display: inline-block; background: #dff2e6; color: #1f6b4a; font-size: 11px; font-weight: 700;
        padding: 3px 10px; border-radius: 99px; margin: 10px 0 4px;}
.badge::before {content: "● "; color: #2ecc71;}
.rname {font-size: 17px; font-weight: 700; margin: 2px 0;}
.meta {color: #7b867f; font-size: 13px; margin: 2px 0;}
.price {color: #ff7a45; font-weight: 700; font-size: 16px;}
div[data-testid="stVerticalBlockBorderWrapper"] {border-radius: 18px; background: #fff;
        box-shadow: 0 2px 12px rgba(0,0,0,.06); transition: .25s;}
div[data-testid="stVerticalBlockBorderWrapper"]:hover {box-shadow: 0 12px 28px rgba(0,0,0,.12);}
.stButton > button {border-radius: 12px; font-weight: 600; width: 100%;}
.total {display: flex; justify-content: space-between; font-weight: 800; font-size: 18px; margin: 10px 0;}

/* Đèn kéo dây (đổi sáng / tối) ở góc phải trên */
.st-key-lampbox {position: fixed; top: 0; right: 22px; width: 150px; height: 170px; z-index: 1000001;}
.st-key-lampbox iframe {display: block; border: 0;}

/* Nút giỏ hàng ở header (bấm được) */
.st-key-cartbtn {display: flex; justify-content: flex-end; margin-right: 150px;}
.st-key-cartbtn .stButton > button {width: auto; background: #1f6b4a; color: #fff; border: 0; border-radius: 99px;
        padding: 8px 20px; font-weight: 700; white-space: nowrap; transition: transform .3s cubic-bezier(.34,1.45,.64,1), background .2s;}
.st-key-cartbtn .stButton > button:hover {background: #2e8b62; color: #fff; transform: translateY(-1px);}
.st-key-cartbtn .stButton > button:active {transform: scale(.95);}
.st-key-cartbtn .stButton > button p {color: #fff;}

/* ---- Rolling quantity stepper (Lucian UX/UI #018, MIT) ---- */
.u018 {--ux-ease:cubic-bezier(.2,.8,.2,1); --ux-spring:cubic-bezier(.34,1.45,.64,1);
       display:flex; justify-content:center; align-items:center; width:100%; height:40px; color:#1d2b24; margin:0;
       position:relative; top:-3px;}
.u018-num {display:flex; justify-content:center; align-items:flex-start; width:34px; height:34px; overflow:hidden; font-size:24px;
       font-weight:780; line-height:34px; font-variant-numeric:tabular-nums; letter-spacing:0;}
.u018-col {display:flex; flex-direction:column; flex:none;
       transition:transform .55s var(--ux-spring), width .4s var(--ux-ease), opacity .3s var(--ux-ease);}
.u018-col span {display:block; height:34px; line-height:34px; text-align:center; margin:0; padding:0;}
[class*="st-key-stp_"] {background:#f1f6f3; border-radius:999px; padding:4px 8px; margin-bottom:12px;}
[class*="st-key-stp_"] [data-testid="stHorizontalBlock"] {flex-wrap:nowrap !important; gap:.2rem !important; align-items:center !important;}
[class*="st-key-stp_"] [data-testid="stColumn"], [class*="st-key-stp_"] [data-testid="column"] {
       min-width:0 !important; flex:1 1 0 !important; width:auto !important;
       display:flex !important; flex-direction:column; align-items:center !important; justify-content:center !important;}
[class*="st-key-stp_"] [data-testid="stColumn"] > div, [class*="st-key-stp_"] [data-testid="stVerticalBlock"] {
       width:100% !important; display:flex; flex-direction:column; align-items:center !important; justify-content:center !important; gap:0 !important;}
[class*="st-key-stp_"] [data-testid="stElementContainer"] {width:100% !important; display:flex; justify-content:center; align-items:center;}
[class*="st-key-stp_"] [data-testid="stMarkdown"], [class*="st-key-stp_"] [data-testid="stMarkdownContainer"] {
       width:100%; display:flex; justify-content:center; align-items:center;}
[class*="st-key-stp_"] [data-testid="stMarkdownContainer"] p {margin:0 !important;}
[class*="st-key-stp_"] .stButton {display:flex; justify-content:center; width:auto !important;}
[class*="st-key-stp_"] .stButton > button {width:40px; height:40px; min-height:40px; padding:0; border-radius:50%;
       font-size:20px; background:#fff; border:0; color:#1d2b24; margin:0;
       transition:transform .4s cubic-bezier(.34,1.45,.64,1), background-color .25s;}
[class*="st-key-stp_"] .stButton > button:hover {background:#e3ece7;}
[class*="st-key-stp_"] .stButton > button:active {transform:scale(.86);}
[class*="st-key-stp_"] .stButton > button[kind="primary"] {background:#1d2b24; color:#f7f5f0;}

/* Tắt hiệu ứng mờ khi rerun, ẩn "Running...", ẩn tooltip */
[data-stale="true"], [data-stale="true"] * {opacity: 1 !important; transition: none !important;}
div[data-testid="stStatusWidget"] {display: none;}
[data-testid="stTooltipContent"] {display: none !important;}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {animation-duration:.001ms !important; transition-duration:.001ms !important;}
}
</style>
"""

DARK_CSS = """
<style>
.stApp {background: #12141a !important; color: #f1ece2;}
.stApp [data-testid="stMarkdownContainer"] *:not(mark):not(.pill):not(.badge):not(code),
.stApp [data-testid="stWidgetLabel"] *, .stApp [data-testid="stMetric"] *, .stApp [data-testid="stExpander"] summary *,
.stApp h1, .stApp h2, .stApp h3, .stApp h4 {color: #f1ece2;}
.stApp .meta, .stApp .trk-id, .stApp .logo small, .stApp small, .stApp [data-testid="stCaptionContainer"],
.stApp [data-testid="stCaptionContainer"] * {color: #9aa3a0 !important;}
.stApp .logo {color: #5fd39a !important;}
.stApp .price {color: #ff9a6b !important;}
.stApp div[data-testid="stVerticalBlockBorderWrapper"] {background: #1c1f27 !important; border-color: rgba(255,255,255,.1) !important;
        box-shadow: 0 2px 14px rgba(0,0,0,.35);}
.stApp hr {border-color: rgba(255,255,255,.12) !important;}
.stApp .pic {background: #262a34;}
.stApp .badge {background: rgba(46,204,113,.16); color: #5fd39a;}
.stApp mark.mention {background: rgba(95,211,154,.18); color: #5fd39a;}
.stApp code {background: #262a34; color: #f1ece2;}

/* Ô nhập, select, popover */
.stApp [data-baseweb="input"], .stApp [data-baseweb="base-input"], .stApp [data-baseweb="textarea"],
.stApp [data-baseweb="select"] > div {background: #1c1f27 !important; border-color: rgba(255,255,255,.14) !important;}
.stApp input, .stApp textarea, .stApp [data-baseweb="select"] * {color: #f1ece2 !important; -webkit-text-fill-color: #f1ece2;}
.stApp input::placeholder, .stApp textarea::placeholder {color: #7d8683 !important; -webkit-text-fill-color: #7d8683;}
[data-baseweb="popover"] ul, [data-baseweb="popover"] li, [data-baseweb="menu"] {background: #1c1f27 !important; color: #f1ece2 !important;}
[data-baseweb="popover"] li:hover {background: #262a34 !important;}

/* Nút */
.stApp .stButton > button {background: #1c1f27; border: 1px solid rgba(255,255,255,.14);}
.stApp .stButton > button * {color: #f1ece2 !important;}
.stApp .stButton > button:hover {background: #262a34;}
.stApp .stButton > button[kind="primary"] {background: #1f6b4a; border-color: #1f6b4a;}
.stApp .stButton > button[kind="primary"] * {color: #fff !important;}
.stApp .stButton > button:disabled {opacity: .45;}
.stApp .st-key-cartbtn .stButton > button {background: #1f6b4a; border: 0;}
.stApp .st-key-cartbtn .stButton > button * {color: #fff !important;}

/* Bộ đếm số lượng */
.stApp [class*="st-key-stp_"] {background: #262a34;}
.stApp [class*="st-key-stp_"] .stButton > button {background: #1c1f27; border: 0;}
.stApp [class*="st-key-stp_"] .stButton > button[kind="primary"] {background: #f1ece2;}
.stApp [class*="st-key-stp_"] .stButton > button[kind="primary"] * {color: #12141a !important;}
.stApp .u018, .stApp .u018 * {color: #f1ece2 !important;}

/* Expander, form, theo dõi đơn */
.stApp [data-testid="stExpander"] details {background: #1c1f27; border-color: rgba(255,255,255,.1);}
.stApp [data-testid="stForm"] {border-color: rgba(255,255,255,.12);}
.stApp .trk-card, .stApp .cmt {background: #1c1f27 !important; box-shadow: 0 2px 14px rgba(0,0,0,.35);}
.stApp .li {border-bottom-color: rgba(255,255,255,.12);}
</style>
"""
