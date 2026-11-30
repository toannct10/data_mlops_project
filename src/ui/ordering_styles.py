"""Shared, contrast-safe color tokens for the teammate ordering design."""

import streamlit as st


def theme_css(dark=False):
    palette = (
        ("#111820", "#1b2530", "#253340", "#f1f5f4", "#bdcbc6", "#91a59c",
         "#4e635c", "#8de0b3", "#226344", "#ffffff", "#244835", "#b3f0cd", "#ffd270")
        if dark else
        ("#f7f6f2", "#ffffff", "#edf2ec", "#28352f", "#4e6257", "#586d60",
         "#a7b5ac", "#245e44", "#28634e", "#ffffff", "#dff1e5", "#205135", "#946000")
    )
    names = ("bg", "surface", "hover", "text", "muted", "placeholder", "border", "accent",
             "primary", "on-primary", "pill", "on-pill", "lamp")
    tokens = ";".join("--foody-" + key + ":" + value for key, value in zip(names, palette, strict=True))
    star_filter = "none" if dark else "brightness(.55)"
    return "<style>:root{color-scheme:" + ("dark" if dark else "light") + ";" + tokens + ";--foody-star-filter:" + star_filter + "}" + RULES + "</style>"


def apply_ordering_styles(*, dark=False):
    st.markdown(theme_css(dark), unsafe_allow_html=True)


RULES = """
:is(.stApp, [role='dialog']), [data-testid='stAppViewContainer'] {
    background:var(--foody-bg)!important;color:var(--foody-text)!important;font-family:Arial,sans-serif;
}
[data-testid='stHeader'] {background:var(--foody-bg)!important}
[data-testid='stToolbar'] {display:none}
.block-container {max-width:1280px;padding:1.5rem 2rem 5rem}
.block-container [data-testid='stLayoutWrapper']:has(> .st-key-lampbox){display:contents}
:is(.stApp, [role='dialog']) h1,:is(.stApp, [role='dialog']) h2,:is(.stApp, [role='dialog']) h3,:is(.stApp, [role='dialog']) h4,:is(.stApp, [role='dialog']) h5,:is(.stApp, [role='dialog']) h6,
:is(.stApp, [role='dialog']) p,:is(.stApp, [role='dialog']) label,:is(.stApp, [role='dialog']) li,:is(.stApp, [role='dialog']) [data-testid='stText'],
:is(.stApp, [role='dialog']) [data-testid='stMarkdownContainer'] {color:var(--foody-text)!important}
h1 {font-size:32px!important;letter-spacing:-1px}h2 {font-size:24px!important}h3 {font-size:20px!important}
:is(.stApp, [role='dialog']) [data-testid='stCaptionContainer'],:is(.stApp, [role='dialog']) [data-testid='stCaptionContainer'] *,
:is(.stApp, [role='dialog']) [data-testid='stWidgetLabel'] p,:is(.stApp, [role='dialog']) small,:is(.stApp, [role='dialog']) .meta {color:var(--foody-muted)!important}
.brand-bar {display:flex;justify-content:space-between;gap:12px;padding:12px 0;
    border-bottom:1px solid var(--foody-border);margin-bottom:8px}
:is(.stApp, [role='dialog']) .brand-bar,:is(.stApp, [role='dialog']) .brand-bar strong,:is(.stApp, [role='dialog']) .brand-bar span {color:var(--foody-accent)!important}
.brand-bar strong {font-size:25px}.brand-bar span {font-size:14px;font-weight:400}
.food-art {display:flex;align-items:center;justify-content:center;font-size:88px;height:190px;
    border-radius:18px;background:var(--foody-hover);margin-bottom:18px}
.food-art.small {height:110px;font-size:58px}
:is(.stApp, [role='dialog']) .aspect-result {display:flex;justify-content:space-between;padding:12px 16px;border-radius:12px;
    background:var(--foody-pill);color:var(--foody-on-pill);margin:6px 0}
:is(.stApp, [role='dialog']) .live-pill,:is(.stApp, [role='dialog']) .badge {background:var(--foody-pill)!important;color:var(--foody-on-pill)!important;
    border-radius:20px;padding:4px 10px;font-size:11px;font-weight:700;letter-spacing:1px}
:is(.stApp, [role='dialog']) [data-testid='stVerticalBlockBorderWrapper'],:is(.stApp, [role='dialog']) [data-testid='stVerticalBlockBorderWrapper']:hover {
    background:var(--foody-surface)!important;border:1px solid var(--foody-border)!important;
    border-radius:20px;box-shadow:0 4px 18px #00000012
}
:is(.stApp, [role='dialog']) [data-testid='stMetricValue'],:is(.stApp, [role='dialog']) [data-testid='stMetricLabel'] * {
    color:var(--foody-accent)!important;font-variant-numeric:tabular-nums;font-weight:700
}
:is(.stApp, [role='dialog']) [data-testid='stWidgetLabel'] p {font-size:13px}
:is(.stApp, [role='dialog']) [data-baseweb='input'],:is(.stApp, [role='dialog']) [data-baseweb='base-input'],:is(.stApp, [role='dialog']) [data-baseweb='textarea'],
:is(.stApp, [role='dialog']) [data-baseweb='select']>div,:is(.stApp, [role='dialog']) input,:is(.stApp, [role='dialog']) textarea {
    background:var(--foody-surface)!important;color:var(--foody-text)!important;
    border-color:var(--foody-border)!important;-webkit-text-fill-color:var(--foody-text)!important
}
:is(.stApp, [role='dialog']) [data-baseweb='select'] * {color:var(--foody-text)!important}
:is(.stApp, [role='dialog']) input::placeholder,:is(.stApp, [role='dialog']) textarea::placeholder {color:var(--foody-placeholder)!important;
    -webkit-text-fill-color:var(--foody-placeholder)!important;opacity:1}
[data-baseweb='popover'] ul,[data-baseweb='popover'] li,[data-baseweb='menu'] {
    background:var(--foody-surface)!important;color:var(--foody-text)!important
}
[data-baseweb='popover'] li:hover {background:var(--foody-hover)!important}
:is(.stApp, [role='dialog']) button {border-radius:12px!important;background:var(--foody-surface)!important;
    color:var(--foody-accent)!important;border-color:var(--foody-border)!important}
:is(.stApp, [role='dialog']) button p,:is(.stApp, [role='dialog']) button span,:is(.stApp, [role='dialog']) button [data-testid='stMarkdownContainer'] {color:inherit!important}
:is(.stApp, [role='dialog']) button:hover {background:var(--foody-hover)!important;border-color:var(--foody-accent)!important}
:is(.stApp, [role='dialog']) button[kind='primary'],:is(.stApp, [role='dialog']) button[kind='primaryFormSubmit'] {
    background:var(--foody-primary)!important;color:var(--foody-on-primary)!important;
    border-color:var(--foody-primary)!important
}
:is(.stApp, [role='dialog']) button:disabled,:is(.stApp, [role='dialog']) button:disabled:hover {opacity:1!important;background:var(--foody-hover)!important;
    color:var(--foody-muted)!important;border-color:var(--foody-border)!important;cursor:not-allowed}
:is(.stApp, [role='dialog']) button:focus-visible,:is(.stApp, [role='dialog']) input:focus-visible,:is(.stApp, [role='dialog']) textarea:focus-visible {
    outline:3px solid var(--foody-accent)!important;outline-offset:3px
}
.st-key-cartbtn button {min-height:44px!important;white-space:nowrap}
.st-key-cartbtn {min-width:170px}
:is(.stApp, [role='dialog']) [data-testid='stAlert'] {background:var(--foody-hover)!important;color:var(--foody-text)!important}
:is(.stApp, [role='dialog']) [data-testid='stAlert'] [data-testid='stMarkdownContainer'],
:is(.stApp, [role='dialog']) [data-testid='stAlert'] p {background:transparent!important;color:inherit!important;overflow-wrap:anywhere}
:is(.stApp, [role='dialog']) [data-testid='stAlert'] {border:1px solid var(--foody-border)!important;border-radius:12px}
[data-testid='stAlert']:has([data-testid='stAlertContentSuccess']){background:var(--foody-pill)!important;color:var(--foody-on-pill)!important;padding:12px 16px!important}
[data-testid='stAlert']:has([data-testid='stAlertContentSuccess']) [data-testid='stAlertContainer']{background:transparent!important;padding:0!important;border:0!important}
[data-testid='stAlert'] [data-testid='stAlertContentSuccess']{background:transparent!important;color:var(--foody-on-pill)!important;padding:0!important;min-width:0;overflow-wrap:anywhere}
:is(.stApp, [role='dialog']) [data-testid='stExpander'] details,:is(.stApp, [role='dialog']) [data-testid='stForm'] {
    background:var(--foody-surface)!important;border-color:var(--foody-border)!important
}
:is(.stApp, [role='dialog']) [data-testid='stExpander'] summary,:is(.stApp, [role='dialog']) [data-testid='stExpander'] summary * {
    color:var(--foody-text)!important
}
:is(.stApp, [role='dialog']) hr {border-color:var(--foody-border)!important}
[role='dialog'] {background:var(--foody-surface)!important;color:var(--foody-text)!important;
    border:1px solid var(--foody-border);border-radius:20px;max-width:calc(100vw - 24px)!important}
[role='dialog'] p,[role='dialog'] h2,[role='dialog'] label,[role='dialog'] [data-testid='stMarkdownContainer'] {
    color:var(--foody-text)!important}
[role='dialog'] [data-testid='stCaptionContainer'] * {color:var(--foody-muted)!important}
[role='dialog'] [data-testid='stForm'] {border:0;padding:0}
[role='dialog'] button {min-height:44px}
[role='dialog'] [data-testid='stFeedback'] button {color:var(--foody-lamp)!important}
[role='dialog'] [role='radio'] img {filter:var(--foody-star-filter)}
@media(max-width:480px){[role='dialog']{width:calc(100vw - 24px)!important;margin:12px!important}
    [role='dialog'] [data-testid='stColumn']{width:100%!important;flex:1 1 100%!important}}
:is(.stApp, [role='dialog']) .price {color:var(--foody-accent)!important}
.st-key-cart_panel {position:sticky;top:30px}.mobile-cart {display:none}
.st-key-order_tracking{max-width:880px;margin:12px auto 0;width:100%;min-width:0;gap:.55rem!important}
.st-key-order_tracking [data-testid='stCaptionContainer']{font-size:13px;line-height:1.5}
.tracking-progress{font-size:13px;font-weight:600;color:var(--foody-muted);margin:12px 0}
.tracking-steps{list-style:none!important;padding:0!important;margin:0 0 18px!important;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}
.tracking-step{display:flex;flex-direction:column;gap:10px;position:relative;min-width:0;padding:0!important}
.tracking-step::after{content:'';position:absolute;left:44px;right:0;top:17px;height:2px;background:var(--foody-border)}
.tracking-step:last-child::after{display:none}.tracking-step.done::after{background:var(--foody-accent)}
.step-marker{height:36px;width:36px;display:grid;place-items:center;border-radius:50%;border:1px solid var(--foody-border);background:var(--foody-surface);font-weight:700;color:var(--foody-muted)}
.tracking-step.done .step-marker,.tracking-step.current .step-marker{background:var(--foody-primary);color:var(--foody-on-primary);border-color:var(--foody-primary)}
.tracking-step.current .step-marker{outline:3px solid var(--foody-pill);outline-offset:2px}
.tracking-step strong{font-size:14px;display:block;line-height:1.4}.tracking-step small{display:block;font-size:12px;color:var(--foody-muted);margin-top:2px}
@media(max-width:760px){.block-container{padding:1.5rem 1rem 6rem}
    .st-key-cartbtn{margin-right:0!important;justify-content:flex-start}
    .tracking-steps{grid-template-columns:1fr;gap:0}.tracking-step{flex-direction:row;align-items:center;padding-bottom:18px!important;gap:14px}
    .tracking-step::after{left:17px;top:40px;bottom:4px;height:auto;width:2px;right:auto}.tracking-step:last-child{padding-bottom:0!important}
    [data-testid='stHorizontalBlock']{flex-wrap:wrap}
    [data-testid='stColumn']{width:100%!important;flex:1 1 100%!important;min-width:0!important}
    .brand-bar strong span{display:none}.food-art{height:150px}.st-key-cart_panel{position:static}
    .mobile-cart{display:block;position:fixed;bottom:12px;left:16px;right:16px;z-index:99;
        background:var(--foody-primary);color:var(--foody-on-primary)!important;border-radius:14px;
        padding:14px;text-align:center;text-decoration:none;box-shadow:0 4px 20px #0002}
}
"""
