"""Conversational Cross Analysis inside the single Business Intelligence page."""

import logging
import os

import pandas as pd
import requests
import streamlit as st


def render_cross_chat(restaurant_id, start, end):
    st.header("Cross Analysis")
    st.caption(
        "Kết hợp Sales, rating, PhoBERT và trích dẫn review từ cùng dữ liệu canonical. Câu hỏi có thể đổi nhà hàng/kỳ; câu hỏi tiếp nối kế thừa phạm vi trước đó."
    )
    key = (str(restaurant_id), str(start), str(end))
    if st.session_state.get("cross_chat_ui_scope") != key:
        st.session_state["cross_chat_ui_scope"] = key
        st.session_state["cross_chat_messages"] = []
        st.session_state["cross_chat_state"] = {}
    if st.button("Bắt đầu cuộc trò chuyện mới", key="cross_chat_reset"):
        st.session_state["cross_chat_messages"] = []
        st.session_state["cross_chat_state"] = {}
    for message in st.session_state.get("cross_chat_messages", []):
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message.get("result"):
                show_evidence(message["result"])
    question = st.chat_input(
        "Đặt câu hỏi về đánh giá và trải nghiệm khách hàng...",
        key="canonical_cross_chat",
        max_chars=2000,
    )
    if question:
        st.session_state["cross_chat_messages"].append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            try:
                with st.status(
                    "Đang lập kế hoạch, đối chiếu dữ liệu và tạo câu trả lời...", expanded=False
                ) as progress:
                    base = os.getenv(
                        "FOODY_BACKEND_URL",
                        "http://rag-backend:8000"
                        if os.path.exists("/.dockerenv")
                        else "http://localhost:8000",
                    )
                    response = requests.post(
                        base + "/cross-analysis",
                        json={
                            "question": question,
                            "restaurant_id": str(restaurant_id),
                            "start_date": str(start),
                            "end_date": str(end),
                            "conversation_state": st.session_state.get("cross_chat_state", {}),
                        },
                        timeout=330,
                    )
                    if response.status_code == 422:
                        st.info(response.json()["detail"])
                        progress.update(label="Cần làm rõ phạm vi", state="complete")
                        return
                    response.raise_for_status()
                    result = response.json()
                    progress.update(label="Đã đối chiếu Sales và Review", state="complete")
                st.markdown(result["answer"])
                show_evidence(result)
                st.session_state["cross_chat_state"] = result.get("conversation_state", {})
                st.session_state["cross_chat_messages"].append(
                    {"role": "assistant", "content": result["answer"], "result": result}
                )
                st.session_state["cross_chat_messages"] = st.session_state["cross_chat_messages"][
                    -12:
                ]
            except (requests.RequestException, ValueError) as error:
                logging.getLogger(__name__).warning(
                    "Cross Analysis request failed: %s", type(error).__name__
                )
                st.error(
                    "Chưa thể hoàn tất lượt phân tích. Hãy thử lại; dữ liệu không bị thay đổi."
                )


def show_sql(details):
    """The statement that checks the figures, ready to paste into a SQL client."""
    if not details:
        return
    verify = details.get("verify") or {}
    statement = verify.get("postgres") or details.get("sql")
    if not statement:
        return
    with st.expander("SQL kiểm chứng"):
        if verify.get("checked"):
            if verify["matched"] == verify["checked"]:
                st.success(
                    f"Đã chạy lại câu SQL này bằng tài khoản chỉ đọc: khớp {verify['matched']}/{verify['checked']} số liệu.")
            else:
                st.warning(
                    f"Câu SQL kiểm chứng chỉ khớp {verify['matched']}/{verify['checked']} số liệu; hãy đối chiếu trước khi dùng.")
        elif details.get("execution_mode") == "STRUCTURED_REQUEST":
            st.caption(str(details.get("validation_status", "")))
        st.markdown("**PostgreSQL** (nguồn web đang dùng)")
        st.code(statement, language="sql")
        if verify.get("snowflake"):
            st.markdown("**Snowflake** (đơn mới đặt từ web cần vài phút để đồng bộ lên kho)")
            st.code(verify["snowflake"], language="sql")
        if verify.get("note"):
            st.caption(verify["note"])


def show_evidence(result):
    """Answer paths attach different details; show what is present and never fail on the rest."""
    if analysis := result.get("analysis"):
        plan = analysis.get("plan") or {}
        if plan.get("start_date") and plan.get("end_date"):
            scope = "Phạm vi: " + str(plan["start_date"]) + " → " + str(plan["end_date"])
            if plan.get("year_resolution"):
                scope += " · " + str(plan["year_resolution"])
            st.caption(scope)
        if analysis.get("supporting_metrics"):
            with st.expander("Supporting metrics", expanded=True):
                st.dataframe(pd.DataFrame(analysis["supporting_metrics"]), hide_index=True)
        if analysis.get("review_evidence"):
            with st.expander("Review evidence"):
                for e in analysis["review_evidence"]:
                    st.caption(
                        " · ".join(
                            str(e[name])
                            for name in ("restaurant_name", "date", "period")
                            if e.get(name)
                        )
                        + " · Review ID "
                        + str(e.get("review_id", "—"))
                    )
                    st.write(e.get("text", ""))
        if freshness := analysis.get("freshness"):
            st.caption(
                "Source: "
                + str(freshness.get("structured_source") or "RAG V3")
                + " · Query checked: "
                + str(freshness.get("checked_at_utc") or "—")
            )
            if freshness.get("data_timestamps"):
                st.caption("Data freshness: " + str(freshness["data_timestamps"]))
            if freshness.get("review_source"):
                st.caption(freshness["review_source"])
        show_sql(result.get("sql_details"))
        return
    show_sql(result.get("sql_details"))
    packet = result.get("evidence_packet")
    if not packet:
        return
    with st.expander("Dữ liệu hỗ trợ và trích dẫn", expanded=False):
        scope = packet["plan"]
        st.caption(
            "Nhà hàng: "
            + ", ".join(packet["restaurant_names"][rid] for rid in scope["restaurant_ids"])
            + " · "
            + scope["start_date"]
            + " → "
            + scope["end_date"]
        )
        facts = [
            {
                "Ref": f["ref"],
                "Nhà hàng": packet["restaurant_names"][f["restaurant_id"]],
                "Kỳ": f["period"],
                "Chỉ số": f["label"],
                "Giá trị": f["display"],
            }
            for f in packet["facts"]
        ]
        st.dataframe(pd.DataFrame(facts), hide_index=True, use_container_width=True)
        for evidence in packet["retrieved_reviews"]:
            st.markdown(
                "**["
                + evidence["ref"]
                + "] "
                + packet["restaurant_names"][evidence["restaurant_id"]]
                + " · "
                + evidence["period"]
                + "**"
            )
            st.write(evidence["text"])
            st.caption("Review ID: " + evidence["review_id"])
        for limitation in packet["data_limitations"]:
            st.caption(limitation)
        st.caption(
            "Chế độ trả lời: "
            + result["answer_mode"]
            + " · Nguồn: canonical PostgreSQL + PhoBERT + Review retrieval"
        )
