"""Auto-refreshing live panel of the System Monitor page."""

from collections import Counter
from datetime import timedelta, timezone

import pandas as pd
import streamlit as st

from src.monitoring import system_status as status
from src.ui.components import badge_row, kpi_card

REFRESH_SECONDS = 15
VIETNAM = timezone(timedelta(hours=7))
ICONS = {
    status.HEALTHY: "🟢 Healthy",
    status.WARNING: "🟡 Warning",
    status.CRITICAL: "🔴 Critical",
    status.UNKNOWN: "⚪ Unknown",
    status.OFF: "⚫ Not enabled",
}
KINDS = {status.HEALTHY: "healthy", status.WARNING: "warning", status.CRITICAL: "danger"}


def clock(value):
    return value.astimezone(VIETNAM).strftime("%d/%m %H:%M:%S")


def components_table(entries):
    st.dataframe(
        pd.DataFrame([
            {
                "Component": e["component"],
                "Status": ICONS[e["status"]],
                "What was observed": e["detail"],
                "Observed at (UTC+7)": clock(e["observed_at"]),
                "Source": e["source"],
            }
            for e in entries
        ]),
        hide_index=True,
        width="stretch",
    )


@st.fragment(run_every=REFRESH_SECONDS)
def live_panel():
    try:
        snapshot = status.collect()
    except Exception as error:
        st.error(f"Status could not be collected ({type(error).__name__}). Nothing older is shown.")
        return
    entries = [e for group in snapshot["groups"].values() for e in group]
    counts = Counter(e["status"] for e in entries)
    st.caption(
        f"Last updated {clock(snapshot['collected_at'])} (UTC+7) · refreshes every "
        f"{REFRESH_SECONDS} seconds. If this time stops advancing, the page is out of date."
    )
    columns = st.columns(5)
    with columns[0]:
        kpi_card(
            "Overall", snapshot["overall"], kind=KINDS.get(snapshot["overall"], "status"), tall=True
        )
    for column, level in zip(
        columns[1:], (status.HEALTHY, status.WARNING, status.CRITICAL, status.UNKNOWN), strict=True
    ):
        with column:
            kpi_card(level.title(), str(counts[level]), kind=KINDS.get(level, "status"), tall=True)
    if counts[status.OFF]:
        badge_row([(f"{counts[status.OFF]} components not enabled in this deployment", "muted")])

    st.subheader("Active alerts")
    if snapshot["alerts"] is None:
        st.info("Alerts are unknown because Prometheus cannot be read.")
    elif snapshot["alerts"]:
        st.dataframe(pd.DataFrame(snapshot["alerts"]), hide_index=True, width="stretch")
    else:
        st.success("Prometheus reports no firing alert.")

    for title, group in snapshot["groups"].items():
        st.subheader(title)
        if title == "Infrastructure":
            for column, entry in zip(st.columns(3), group[:3], strict=True):
                with column:
                    percent = entry["percent"]
                    kpi_card(
                        entry["component"],
                        "No data" if percent is None else f"{percent:.1f}%",
                        kind=KINDS.get(entry["status"], "status"),
                        detail=ICONS[entry["status"]],
                    )
        components_table(group)
        if title == "Data pipeline":
            st.caption(
                "Snowflake and dbt are reported from the results of Airflow tasks. This page does "
                "not query Snowflake, so that opening it never resumes the warehouse."
            )

    if snapshot["containers"]:
        with st.expander(f"Containers ({len(snapshot['containers'])})"):
            st.dataframe(
                pd.DataFrame(snapshot["containers"]).assign(
                    status=lambda frame: frame.status.map(ICONS)
                ),
                hide_index=True,
                width="stretch",
                column_config={
                    "cpu_cores": st.column_config.NumberColumn("CPU cores", format="%.3f"),
                    "memory_mib": st.column_config.NumberColumn("Memory MiB", format="%.0f"),
                },
            )
