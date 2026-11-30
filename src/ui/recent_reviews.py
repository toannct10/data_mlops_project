"""One chronological local review projection; no cloud/encoder calls on rerender."""

import math
from datetime import UTC, datetime
from numbers import Number
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml


def test_review_ids():
    path = Path("config/live_review_test_records.yaml")
    return (
        set((yaml.safe_load(path.read_text("utf-8")) or {}).get("review_ids", []))
        if path.exists()
        else set()
    )


def stamp(value):
    if hasattr(value, "to_pydatetime"):
        value = value.to_pydatetime()
    if value is None or str(value) in {"NaT", "nan", "None"}:
        return datetime.min.replace(tzinfo=UTC)
    if not isinstance(value, datetime):
        value = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    # This projection reads PostgreSQL timestamps. Never mutate Snowflake NTZ.
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def merge_reviews(historical, live, *, include_tests=False, limit=30):
    marked = test_review_ids()
    merged = {}
    for row in [*historical, *live]:
        item = dict(row)
        rid = str(item["review_id"])
        if rid in marked and not include_tests:
            continue
        item["is_test"] = rid in marked
        item["timestamp"] = stamp(
            item.get("review_timestamp") or item.get("created_at") or item.get("calendar_date")
        )
        item["display_time"] = (
            item["timestamp"].astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).strftime("%d/%m/%Y %H:%M")
        )
        item["live"] = item.get("source") == "live_web" or "customer_aspect_ratings" in item
        item["rating_scale"] = 5 if item["live"] else 10
        item["rating"] = item.get("original_rating", item.get("rating"))
        merged[rid] = item  # Operational feedback wins over a mirrored duplicate.
    return sorted(merged.values(), key=lambda r: (r["timestamp"], r["review_id"]), reverse=True)[
        :limit
    ]


def render_reviews(historical, live, restaurant_name):
    import streamlit as st

    from src.ordering.review_analysis import read_analysis
    from src.ui.review_projection import project_analysis

    st.html("""<style>
    [class*=st-key-review_phobert_] [data-testid=stExpander] summary {
        padding: .25rem .5rem; min-height: 2rem;
    }
    [class*=st-key-review_phobert_] [data-testid=stExpander] summary p {
        font-size: .8rem; font-weight: 400; opacity: .9;
    }
    </style>""")

    def aspects_view(aspects):
        if aspects:
            with st.container(key="review_phobert_" + str(row["review_id"])), st.expander("PhoBERT"):
                st.caption("Dự đoán khía cạnh · độ tin cậy")
                for item in aspects:
                    score = item.get('score')
                    confidence = f" · {score:.1%}" if isinstance(score, Number) and math.isfinite(score) else ""
                    st.caption(f"{item['label']} · {item['sentiment']}{confidence}")

    st.subheader("Recent Reviews")
    include_tests = st.checkbox(
        "Chẩn đoán: hiển thị review kiểm thử", value=False, key="recent_review_diagnostics"
    )
    rows = merge_reviews(historical, live, include_tests=include_tests)
    if not rows:
        st.caption("Chưa có đánh giá trong khoảng thời gian đã chọn.")
    for row in rows:
        with st.container(border=True):
            rating = row.get("rating")
            rating_text = (
                f" · {rating:g}/{row['rating_scale']}"
                if isinstance(rating, Number)
                and not isinstance(rating, bool)
                and math.isfinite(rating)
                else " · Không chấm điểm"
            )
            st.caption(
                f"{restaurant_name} · {row['display_time']}"
                + rating_text
                + (" · Live Ordering" if row["live"] else " · Historical")
            )
            st.write(row["review_text"])
            if row["is_test"]:
                st.caption("Synthetic acceptance · Chỉ hiển thị trong chẩn đoán")
            if row["live"] and "customer_aspect_ratings" in row:
                has_comment = bool(row['review_text'].strip())
                analysis = read_analysis(row["review_id"]) if has_comment else {"status": "UNAVAILABLE"}
                analysis = project_analysis(row["review_text"], analysis)
                if include_tests:
                    st.caption("PhoBERT · " + analysis["status"])
                elif has_comment and analysis['status'] != 'SUCCESS':
                    st.caption({'PENDING':'Đang phân tích bình luận…',
                                'FAILED':'Chưa phân tích được bình luận. Vui lòng thử lại sau.',
                                'UNAVAILABLE':'Phân tích bình luận hiện chưa khả dụng.'}.get(analysis['status'], 'Chưa có kết quả phân tích.'))
                if not has_comment:
                    st.caption("Chưa có bình luận để phân tích.")
                if analysis["status"] == "SUCCESS":
                    label = analysis["result"].get("overall_sentiment")
                    if label in {"POSITIVE", "NEGATIVE", "NEUTRAL", "NOT_RELEVANT"}:
                        st.markdown("**" + label.replace("_", " ").title() + "**")
                    aspects_view(analysis["result"].get("aspects", []))
                    if include_tests:
                        st.caption("Tổng hợp theo quy tắc aspect; Not Relevant do relevance gate quyết định.")
                        st.caption(analysis['result'].get('aspect_status', ''))
                        st.caption(analysis["result"].get("metadata", {}).get("preprocessing", ""))
            elif row.get("absa_model_version"):
                analysis = project_analysis(row["review_text"], {
                    "status": "SUCCESS", "result": {
                        "overall_sentiment": row.get("overall_sentiment"),
                        "aspects": row.get("stored_aspects", []),
                        "metadata": {"version": row["absa_model_version"]},
                    },
                })
                if analysis["status"] == "SUCCESS":
                    label = analysis["result"]["overall_sentiment"]
                    st.markdown("**" + label.replace('_', ' ').title() + "**")
                    aspects_view(analysis["result"].get('aspects', []))
                    if include_tests:
                        st.caption("PhoBERT đã lưu · " + str(row.get("overall_sentiment") or "Không có nhãn tổng hợp"))
                        st.caption(str(analysis["result"]["metadata"]["relevance_gate"]))
                else:
                    st.caption("Phân tích bình luận hiện chưa khả dụng.")
            elif row["live"]:
                st.caption("Chưa có kết quả phân tích cho bình luận này.")
            if include_tests:
                with st.expander("Nguồn và định danh"):
                    st.caption(row["review_id"])
