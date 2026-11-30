"""Current architecture and observed cloud pipeline health."""

from html import escape

import streamlit as st


@st.cache_data(ttl=15, show_spinner=False)
def _pipeline_status():
    import os
    from datetime import UTC, datetime

    import psycopg

    from src.monitoring import system_status

    def connect():
        return psycopg.connect(
            os.environ["FOODY_DATABASE_URL"], connect_timeout=1,
            options="-c statement_timeout=1500 -c default_transaction_read_only=on",
        )

    now = datetime.now(UTC)
    database = system_status.database_state(connect)
    records = system_status.read_ledger()
    entries = system_status.sync_items(records, database, now)
    return {
        "status": system_status.worst([e["status"] for e in entries])
        if system_status.sync_enabled(records)
        else system_status.OFF,
        "entries": entries,
        "pending": database.get("pending") if system_status.sync_enabled(records) else None,
        "checked": (records.get("quality_gate") or {}).get("last_success_utc"),
    }


def render_sidebar_details():
    st.sidebar.markdown("<div class='foody-eyebrow'>System status</div>", unsafe_allow_html=True)
    pipeline = _pipeline_status()
    label = pipeline["status"]
    tone = {"HEALTHY": "good", "CRITICAL": "danger", "NOT ENABLED": "muted"}.get(label, "warn")
    stamp = pipeline.get("checked")
    updated = (
        escape(str(stamp)[:19].replace("T", " ")) + " UTC" if stamp else "Not yet observed"
    )
    pending = pipeline["pending"]
    st.sidebar.markdown(
        '<div class="foody-sidebar-card"><strong>Runtime</strong><br>'
        "Operational Database · PostgreSQL<br>Analytics Warehouse · Snowflake<br>"
        "Sales AI · Text-to-SQL<br>Cross AI · SQL + RAG + PhoBERT<br>LLM · Qwen2.5-3B<br>"
        "Pipeline · Airflow → S3 → Snowflake → dbt<br>"
        f'<span class="foody-badge {tone}">{escape(label)}</span><br>'
        f"Events waiting for sync · {pending if pending is not None else '—'}<br>"
        f'<span class="foody-sidebar-muted">Last successful sync check: {updated}</span></div>',
        unsafe_allow_html=True,
    )
    with st.sidebar.expander("Pipeline observations"):
        for entry in pipeline["entries"]:
            st.caption(f"{entry['component']} · {entry['status']} · {entry['detail']}")
