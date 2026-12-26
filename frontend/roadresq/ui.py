from __future__ import annotations

import html
from typing import Any

import streamlit as st

from roadresq.config import FRONTEND_ROOT

PALETTE = {
    "red": "#F05A60",
    "green": "#37C991",
    "yellow": "#E9B949",
    "grey": "#98A5B5",
    "blue": "#74A9FF",
}


def inject_theme() -> None:
    st.markdown(
        """
        <style>
        :root { color-scheme:dark; --rr-bg:#090F18; --rr-panel:#111B28; --rr-panel2:#172333; --rr-line:#28374A; --rr-text:#F4F7FB; --rr-muted:#97A5B7; --rr-red:#F05A60; --rr-green:#37C991; --rr-yellow:#E9B949; }
        html, body, [class*="css"] { font-family:Inter,'Segoe UI',Arial,sans-serif; }
        .stApp { background:radial-gradient(ellipse at 84% -12%,rgba(55,91,151,.19),transparent 39%),linear-gradient(145deg,#0B111B 0%,#090F18 64%); color:var(--rr-text); }
        [data-testid="stHeader"] { background:rgba(9,15,24,.84); border-bottom:1px solid rgba(40,55,74,.46); }
        [data-testid="stSidebar"] { background:linear-gradient(180deg,#111B28 0%,#0D1520 52%,#0B121B 100%); border-right:1px solid #243246; }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color:#AFBBC8; }
        .block-container { padding:1.8rem 2rem 3rem; max-width:1560px; }
        h1,h2,h3 { font-family:Inter,'Segoe UI',Arial,sans-serif; letter-spacing:-.035em; color:#F8FAFD; }
        h1 { font-size:2.15rem!important; line-height:1.12!important; } h2 { font-size:1.35rem!important; } h3 { font-size:1.03rem!important; }
        [data-testid="stMetric"] { min-height:112px; background:linear-gradient(145deg,rgba(25,38,55,.96),rgba(16,25,37,.96)); border:1px solid #2B3A4D; border-radius:17px; padding:17px 19px; box-shadow:0 12px 30px rgba(0,0,0,.16); transition:border-color .18s ease,transform .18s ease; }
        [data-testid="stMetric"]:hover { border-color:#425671; transform:translateY(-2px); }
        [data-testid="stMetricLabel"] { color:#A8B5C5!important; font-size:.77rem!important; font-weight:650!important; letter-spacing:.025em; } [data-testid="stMetricValue"] { color:#F5F7FA!important; font-family:Inter,'Segoe UI',Arial,sans-serif; font-size:2rem!important; font-weight:720!important; }
        [data-testid="stMetricDelta"] { font-size:.72rem!important; }
        div[data-testid="stVerticalBlockBorderWrapper"] { border-color:#29394D!important; border-radius:17px!important; background:linear-gradient(145deg,rgba(18,28,41,.86),rgba(15,23,34,.78)); box-shadow:0 12px 32px rgba(0,0,0,.10); }
        div.stButton > button, div.stFormSubmitButton > button { border-radius:10px; min-height:2.65rem; font-weight:650; border:1px solid #35465D; transition:transform .15s ease,border-color .15s ease,background .15s ease,box-shadow .15s ease; }
        div.stButton > button:hover, div.stFormSubmitButton > button:hover { border-color:#7187A4; transform:translateY(-1px); box-shadow:0 7px 17px rgba(0,0,0,.17); }
        button[kind="primary"] { background:linear-gradient(135deg,#F05A60,#D9414B)!important; border:0!important; color:white!important; box-shadow:0 7px 20px rgba(224,64,75,.20); }
        input, textarea, [data-baseweb="select"] > div { border-radius:9px!important; }
        [data-testid="stTextInput"] input:focus,[data-testid="stTextArea"] textarea:focus { border-color:#638DCF!important; box-shadow:0 0 0 1px #638DCF!important; }
        [data-testid="stDataFrame"] { border:1px solid #2B3B50; border-radius:13px; overflow:hidden; background:#111A26; }
        [data-testid="stTabs"] [role="tablist"] { gap:7px; border-bottom:1px solid #29384B; }
        [data-testid="stTabs"] button[role="tab"] { border-radius:9px 9px 0 0; padding:.68rem .95rem; color:#AAB6C5; }
        [data-testid="stTabs"] button[role="tab"][aria-selected="true"] { color:#FFF; border-bottom-color:var(--rr-red); }
        [data-testid="stExpander"] { border:1px solid #28374A!important; border-radius:12px!important; background:rgba(17,26,38,.45); }
        hr { border-color:#28374A; }
        .rr-brand { display:flex; align-items:center; justify-content:center; padding:4px 0 15px; border-bottom:1px solid #28374A; margin-bottom:17px; }
        .rr-brand img { display:block; width:min(100%,252px); height:auto; object-fit:contain; }
        .rr-content-brand img { width:min(100%,330px); }
        .rr-brand-name,.rr-brand-tag { display:none; }
        .rr-eyebrow { text-transform:uppercase; letter-spacing:1.45px; font-size:10px; color:#93A2B5; font-weight:750; margin-bottom:7px; }
        .rr-page-head { display:flex; align-items:flex-end; justify-content:space-between; gap:16px; margin:0 0 22px; padding:0 0 18px; border-bottom:1px solid rgba(42,58,77,.74); }
        .rr-page-head h1 { margin:0; }
        .rr-subtitle { color:#A3AFBE; font-size:14px; margin-top:8px; max-width:780px; line-height:1.55; }
        .rr-card-title { font:700 15px Inter,'Segoe UI',Arial,sans-serif; color:#F2F5F9; margin:0 0 5px; }
        .rr-card-copy { font-size:12px; color:#92A0B1; line-height:1.55; }
        .rr-pill { display:inline-flex; align-items:center; gap:6px; border:1px solid; border-radius:100px; padding:4px 9px; font-size:10px; font-weight:750; letter-spacing:.35px; text-transform:uppercase; white-space:nowrap; }
        .rr-alert { border:1px solid #675323; background:linear-gradient(110deg,rgba(233,185,73,.13),rgba(233,185,73,.045)); border-radius:13px; padding:13px 15px; color:#F0D995; font-size:13px; line-height:1.55; box-shadow:inset 3px 0 0 rgba(233,185,73,.7); }
        .rr-danger { border-color:#693238; background:linear-gradient(110deg,rgba(240,90,96,.15),rgba(240,90,96,.045)); color:#FFC0C2; box-shadow:inset 3px 0 0 rgba(240,90,96,.8); }
        .rr-success { border-color:#205541; background:linear-gradient(110deg,rgba(55,201,145,.13),rgba(55,201,145,.04)); color:#9DE9C9; box-shadow:inset 3px 0 0 rgba(55,201,145,.8); }
        .rr-info { border-color:#294B74; background:linear-gradient(110deg,rgba(116,169,255,.13),rgba(116,169,255,.04)); color:#C2D9FF; box-shadow:inset 3px 0 0 rgba(116,169,255,.8); }
        .rr-section { display:flex; align-items:center; gap:10px; margin:24px 0 13px; color:#E9EDF3; font:700 15px Inter,'Segoe UI',Arial,sans-serif; letter-spacing:-.01em; }
        .rr-section:before { content:''; width:3px; height:17px; border-radius:5px; background:linear-gradient(180deg,#FF777A,#D9414B); box-shadow:0 0 12px rgba(240,90,96,.32); }
        .rr-kicker { color:#8392A4; font-size:11px; }
        .rr-footer { margin-top:24px; padding-top:14px; border-top:1px solid #263447; color:#8190A2; font-size:11px; line-height:1.5; }
        [data-testid="stSidebar"] .stRadio > label { display:none; }
        [data-testid="stSidebar"] [role="radiogroup"] { gap:5px; }
        [data-testid="stSidebar"] [role="radiogroup"] label { padding:8px 10px!important; border:1px solid transparent; border-radius:10px; transition:background .15s ease,border-color .15s ease; }
        [data-testid="stSidebar"] [role="radiogroup"] label:hover { background:rgba(255,255,255,.045); }
        [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) { background:linear-gradient(100deg,rgba(240,90,96,.14),rgba(240,90,96,.055)); border-color:rgba(240,90,96,.28); box-shadow:inset 3px 0 0 #F05A60; }
        [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p { color:#FFF!important; font-weight:700; }
        [data-testid="stCaptionContainer"] { color:#8B99AA; }
        @media (max-width:900px) { .block-container{padding:1.25rem 1.2rem 2rem} [data-testid="stMetric"]{padding:14px;min-height:100px} }
        @media (max-width:600px) { .block-container{padding:1rem .85rem 1.75rem}.rr-page-head{display:block;margin-bottom:17px;padding-bottom:14px}.rr-page-head h1{font-size:1.65rem!important}.rr-subtitle{font-size:13px}.rr-brand img{width:min(100%,220px)} }
        </style>
        """,
        unsafe_allow_html=True,
    )


def logo_data_uri() -> str:
    path = FRONTEND_ROOT / "assets" / "roadresq_logo.svg"
    svg = path.read_text(encoding="utf-8")
    import base64

    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def sidebar_brand() -> None:
    uri = logo_data_uri()
    st.sidebar.markdown(
        f'<div class="rr-brand"><img src="{uri}" alt="RoadResQ — Intelligent Crash Response and Emergency Coordination"></div>',
        unsafe_allow_html=True,
    )


def content_brand() -> None:
    uri = logo_data_uri()
    st.markdown(
        f'<div class="rr-brand rr-content-brand" style="justify-content:flex-start;border:0;margin:0 0 15px;padding:0"><img src="{uri}" alt="RoadResQ — Intelligent Crash Response and Emergency Coordination"></div>',
        unsafe_allow_html=True,
    )


def page_header(title: str, subtitle: str, eyebrow: str = "COORDINATION CENTER") -> None:
    st.markdown(
        f'<div class="rr-page-head"><div><div class="rr-eyebrow">{html.escape(eyebrow)}</div><h1>{html.escape(title)}</h1><div class="rr-subtitle">{html.escape(subtitle)}</div></div></div>',
        unsafe_allow_html=True,
    )


def section(title: str) -> None:
    st.markdown(f'<div class="rr-section">{html.escape(title)}</div>', unsafe_allow_html=True)


def alert(message: str, tone: str = "warning") -> None:
    cls = {"warning": "rr-alert", "danger": "rr-alert rr-danger", "success": "rr-alert rr-success", "info": "rr-alert rr-info"}.get(tone, "rr-alert")
    st.markdown(f'<div class="{cls}">{html.escape(message)}</div>', unsafe_allow_html=True)


def status_pill(value: Any) -> str:
    text = "Unknown" if value is None or value == "" else str(value)
    low = text.lower()
    if any(word in low for word in ("not confirmed", "not verified", "pending", "unknown", "required", "reported", "in progress")):
        color = PALETTE["yellow"] if low not in ("unknown", "not configured") else PALETTE["grey"]
    elif any(word in low for word in ("critical", "failed", "cancelled", "closed", "unavailable", "out of service")):
        color = PALETTE["red"]
    elif any(word in low for word in ("available", "verified", "confirmed", "healthy", "completed", "answered")):
        color = PALETTE["green"]
    elif any(word in low for word in ("simulated", "busy", "no answer")):
        color = PALETTE["grey"]
    else:
        color = PALETTE["blue"]
    return f'<span class="rr-pill" style="color:{color};border-color:{color}55;background:{color}14">{html.escape(text)}</span>'


def show_api_error(message: str, status_code: int | None = None) -> None:
    tone = "danger" if status_code in (401, 403, 404, 409, 422) else "warning"
    alert(message, tone)


def display_value(value: Any) -> str:
    if value is None or value == "":
        return "Unknown"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    return str(value)


def dataframe(rows: list[dict[str, Any]], *, empty: str = "No records returned by the backend.") -> None:
    if not rows:
        st.caption(empty)
        return
    st.dataframe(rows, use_container_width=True, hide_index=True)
