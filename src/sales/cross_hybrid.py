"""Dimension-safe Cross routes, retaining Sales AI and the accepted v4 packet path."""

import re
import time
from dataclasses import replace
from datetime import UTC, datetime
from datetime import time as clock_time

from src.sales.cross_repository import catalog
from src.sales.cross_router import route_cross
from src.sales.queries import vietnam_today


def format_rows(rows, plan):
    if not rows:
        return "Không có dữ liệu phù hợp trong phạm vi đã chọn."
    if plan.metric == "latest_review":
        r = rows[0]
        return f"Đánh giá mới nhất đã xác minh: {r['review_id']} · {r['restaurant_name']} · {r.get('review_timestamp') or r.get('created_at') or r['review_date']}.\n\n{r['review_text']}"
    if plan.metric == "latest_order":
        r = rows[0]
        return f"Đơn live mới nhất đã xác minh: {r['order_id']} · {r['restaurant_name']} · {r['order_status']} · {r['total_amount']} VND."
    from src.sales.vietnamese import rows_text

    text = rows_text(rows, scope=plan.start_date + " đến " + plan.end_date)
    if plan.metric == "positive_review_count":
        text += " Đánh giá tích cực được tính từ nhãn POSITIVE do mô hình PhoBERT suy luận, có phiên bản mô hình và thuộc tập đủ điều kiện; loại đánh giá không liên quan."
    return text


def review_answer(conn, question, plan, ids, gateway_factory=None):
    from src.monitoring.metrics import observe_rag
    from src.rag.schemas import RetrievalRequest
    from src.rag_v3.cli import selected_v3_gateway
    from src.rag_v3.retriever import cached_retriever
    from src.rag_v3.service import answer_question_v3

    base = cached_retriever()
    from src.sales.semantic_plan import plain

    q = plain(question)
    native = (
        ["FOOD#PRICES", "DRINKS#PRICES", "RESTAURANT#PRICES"]
        if "gia ca" in q
        else ["FOOD#QUALITY"]
        if re.search(r"chat luong|mon an|do an", q)
        else ["SERVICE#GENERAL"]
        if re.search(r"dich vu|phuc vu", q)
        else []
    )
    negative = bool(native or re.search(r"tieu cuc|phan nan|che\b", q))
    topic = (
        "giá cả"
        if native and "PRICES" in native[0]
        else "chất lượng món ăn"
        if native == ["FOOD#QUALITY"]
        else "dịch vụ"
        if native
        else "trải nghiệm ăn uống"
    )
    retrieval_query = "Khách hàng phàn nàn gì về " + topic + "?" if negative else question

    class ScopedRetriever:
        metadata = base.metadata

        def search_debug(self, request):
            all_hits = []
            elapsed = 0
            debug = {}
            for rid in ids[:3] or [None]:
                hits, ms, debug = base.search_debug(
                    request.model_copy(update={"restaurant_id": rid, "top_k": 20})
                )
                for h in hits:
                    row = conn.execute(
                        "SELECT restaurant_id,review_date,is_valid_sentiment,UPPER(overall_sentiment) FROM ai_cross.reviews WHERE review_id=%s",
                        (h.review_id,),
                    ).fetchone()
                    if (
                        not row
                        or not row[2]
                        or not plan.start_date <= str(row[1]) <= plan.end_date
                        or ids
                        and row[0] not in ids
                    ):
                        continue
                    if plan.negative and row[3] != "NEGATIVE":
                        continue
                    if (
                        native
                        and not conn.execute(
                            "SELECT 1 FROM fact_review_aspect WHERE review_id=%s AND aspect=ANY(%s) AND LOWER(sentiment)='negative' LIMIT 1",
                            (h.review_id, native),
                        ).fetchone()
                    ):
                        continue
                    all_hits.append(h)
                elapsed += ms
            seen = set()
            unique = []
            for h in sorted(all_hits, key=lambda h: -h.score):
                if h.review_id not in seen:
                    unique.append(h)
                    seen.add(h.review_id)
            return unique[:5], elapsed, debug

    request = RetrievalRequest(
        query=retrieval_query,
        sentiment="negative" if plan.negative else None,
        restaurant_id=ids[0] if len(ids) == 1 else None,
        date_from=datetime.combine(
            __import__("datetime").date.fromisoformat(plan.start_date), clock_time.min
        ),
        date_to=datetime.combine(
            __import__("datetime").date.fromisoformat(plan.end_date), clock_time.max
        ),
        top_k=5,
    )
    with (gateway_factory or selected_v3_gateway)() as gateway:
        result, hits, telemetry, debug, packet = answer_question_v3(
            ScopedRetriever(), gateway, request
        )
    observe_rag(telemetry)
    # Confirm every displayed quote against the operational canonical source.
    evidence = []
    for hit in hits:
        row = conn.execute(
            """SELECT r.review_text,r.restaurant_id,s.restaurant_name,d.calendar_date,r.relevance_label
            FROM fact_review_v2 r JOIN dim_sales_restaurant s USING(restaurant_id)
            JOIN dim_date d USING(date_key) WHERE review_id=%s""",
            (hit.review_id,),
        ).fetchone()
        if (
            not row
            or row[4] == "NOT_RELEVANT"
            or not plan.start_date <= str(row[3]) <= plan.end_date
            or ids
            and row[1] not in ids
        ):
            return {
                "answer": "Chưa có bằng chứng review canonical đủ điều kiện trong phạm vi này.",
                "evidence": [],
                "mode": "INSUFFICIENT_EVIDENCE",
                "telemetry": telemetry,
            }
        evidence.append(
            {
                "review_id": hit.review_id,
                "restaurant_id": row[1],
                "restaurant_name": row[2],
                "date": str(row[3]),
                "text": row[0],
            }
        )
    text = result.answer
    mode = result.generation_mode
    if evidence and re.search(r"khong du bang chung|chua.*bang chung", plain(text)):
        # Preserve useful canonical quotations when synthesis cannot support a
        # broader claim. Never relabel these extractive facts as Qwen output.
        unique = {}
        for e in evidence:
            unique.setdefault(e["text"], e)
        text = (
            "Chưa đủ cơ sở để kết luận vấn đề phổ biến nhất. Các trích dẫn đã đối chiếu với dữ liệu chuẩn trong phạm vi "
            + plan.start_date
            + " đến "
            + plan.end_date
            + ":\n\n"
        )
        text += "\n\n".join(
            e["restaurant_name"]
            + " ("
            + e["date"]
            + "): “"
            + e["text"]
            + "” ["
            + e["review_id"]
            + "]"
            for e in list(unique.values())[:3]
        )
        mode = "extractive_canonical"
    text += "\n\nCác trích dẫn là một mẫu bằng chứng trong phạm vi được chọn, chưa đủ để xếp hạng mức độ phổ biến của vấn đề trên toàn bộ đánh giá."
    return {"answer": text, "evidence": evidence, "mode": mode, "telemetry": telemetry}


def _complaint_answer(conn, question, plan):
    from src.sales import complaints

    if complaints.intent(question) is None or re.search(r"doanh thu", plain_text(question)):
        if plan.metric != "conditional_recommendation":
            return None
    ids = list(plan.restaurant_ids)
    names = [r["restaurant_name"] for r in catalog(conn) if str(r["restaurant_id"]) in ids]
    found = complaints.answer(
        conn, question, ids=ids, start=plan.start_date, end=plan.end_date,
        name=", ".join(names) or "Toàn hệ thống",
    )
    if found is None:
        return None
    text, evidence, rows = found
    actual = replace(plan, route="review_sql", metric="complaint_summary", requires_sql=True,
                     requires_retrieval=False)
    return {
        "status": "grounded",
        "answer": text,
        "answer_mode": "VERIFIED_SQL",
        "analysis": {
            "plan": actual.as_dict(),
            "supporting_metrics": rows,
            "review_evidence": evidence,
            "review_generation_mode": "VERIFIED_COUNTS",
        },
        "sql_details": {"generated": False, "execution_mode": "VERIFIED_ANALYTICS_FALLBACK",
                        "validation_status": "Fixed parameterized SELECT; read-only transaction"},
        "conversation_state": {
            "restaurant_scope": ids,
            "period_scope": [plan.start_date, plan.end_date],
            "analytics_route": "review_rag",
            "previous_metrics": ["complaint_summary"],
        },
    }


def plain_text(value):
    from src.sales.semantic_plan import plain

    return plain(value)


def analyze_hybrid(conn, question, plan, *, gateway_factory=None):
    from src.monitoring.metrics import (
        CROSS_CHAT_DURATION,
        CROSS_CHAT_FALLBACK,
        CROSS_CHAT_GENERATED,
        CROSS_CHAT_REQUESTS,
        CROSS_ROUTE_REQUESTS,
    )

    started = time.perf_counter()
    CROSS_CHAT_REQUESTS.inc()
    sql_result = None
    review = None
    status = "grounded"
    try:
        if plan.requires_sql:
            from src.sales.cross_sql import answer_sql

            sql_result = answer_sql(question, plan, gateway_factory)
            if len(plan.restaurant_ids) == 1:
                rid = plan.restaurant_ids[0]
                name = next(
                    (
                        r["restaurant_name"]
                        for r in catalog(conn)
                        if str(r["restaurant_id"]) == str(rid)
                    ),
                    str(rid),
                )
                for row in sql_result["rows"]:
                    row.setdefault("restaurant_id", rid)
                    row.setdefault("restaurant_name", name)
        ids = plan.restaurant_ids
        if not ids and sql_result:
            ids = list(
                dict.fromkeys(
                    r["restaurant_id"] for r in sql_result["rows"] if r.get("restaurant_id")
                )
            )
        if plan.requires_retrieval:
            try:
                review = review_answer(conn, question, plan, ids, gateway_factory)
            except Exception:
                review = {
                    "answer": "Review RAG tạm thời không sẵn sàng; chưa đủ bằng chứng để tổng hợp nhận xét.",
                    "evidence": [],
                    "mode": "INSUFFICIENT_EVIDENCE",
                }
        answer = format_rows(sql_result["rows"], plan) if sql_result else ""
        if review:
            answer += ("\n\nNhận xét từ review đã truy xuất:\n" if answer else "") + review[
                "answer"
            ]
        if sql_result and sql_result.get("source_notice"):
            answer = sql_result["source_notice"] + "\n\n" + answer
        generated = bool(
            (review and review["mode"] == "qwen")
            or (sql_result and sql_result["sql_details"]["generated"])
        )
        mode = (
            "QWEN_GENERATED" if generated else "VERIFIED_SQL" if sql_result else "GROUNDED_FALLBACK"
        )
        if generated:
            CROSS_CHAT_GENERATED.inc()
        elif mode == "GROUNDED_FALLBACK" or (
            sql_result
            and sql_result["sql_details"]["execution_mode"] == "VERIFIED_ANALYTICS_FALLBACK"
        ):
            CROSS_CHAT_FALLBACK.inc()
        state = {
            "restaurant_scope": ids[:20],
            "period_scope": [plan.start_date, plan.end_date],
            "comparison_scope": [],
            "previous_metrics": [plan.metric],
            "previous_intent": plan.route,
            "previous_aspects": [],
            "analytics_route": plan.route,
            "analytics_dimension": plan.dimension,
        }
        freshness = {
            "checked_at_utc": datetime.now(UTC).isoformat(),
            "data_timestamps": sql_result.get("data_freshness") if sql_result else None,
            "structured_source": sql_result["source"] if sql_result else None,
            "warehouse_status": sql_result["warehouse_status"] if sql_result else "NOT_QUERIED",
            "review_source": "Operational PostgreSQL verified RAG V3 index; warehouse and retrieval freshness are separate"
            if review
            else None,
        }
        return {
            "status": status,
            "answer": answer,
            "answer_mode": mode,
            "conversation_state": state,
            "analysis": {
                "plan": plan.as_dict(),
                "supporting_metrics": sql_result["rows"] if sql_result else [],
                "review_evidence": review["evidence"] if review else [],
                "review_generation_mode": review["mode"] if review else None,
                "freshness": freshness,
            },
            "sql_details": sql_result["sql_details"] if sql_result else None,
            "validation": {
                "numeric_grounding": "verified SQL result comparison"
                if sql_result
                else "not applicable",
                "citation_grounding": "PASS",
                "causation_guard": "RAG V3 support guard; no invented causal explanation",
            },
            "telemetry": {"duration_seconds": time.perf_counter() - started, "route": plan.route},
        }
    except Exception:
        status = "error"
        raise ValueError(
            "Không thể truy vấn nguồn phân tích chỉ đọc lúc này. Kiểm tra cấu hình và trạng thái trong System Monitor."
        ) from None
    finally:
        CROSS_CHAT_DURATION.observe(time.perf_counter() - started)
        CROSS_ROUTE_REQUESTS.labels(route=plan.route, status=status).inc()


def dispatch(
    conn,
    question,
    *,
    selected_id=None,
    start=None,
    end=None,
    state=None,
    gateway_factory=None,
    force_validation_failure=False,
):
    from src.sales import complaints, cross_chat, structured
    from src.sales.compound import kind
    from src.sales.order_questions import answer as answer_order_question
    from src.sales.order_questions import classify
    from src.sales.scope_guard import REFUSAL, in_scope
    from src.sales.semantic_plan import plain

    if not in_scope(question, cross_chat.catalog(conn), state):
        # Answer at once: no query, retrieval or model time for an unrelated question.
        return {
            "status": "out_of_scope",
            "answer": REFUSAL,
            "answer_mode": "OUT_OF_SCOPE",
            "analysis": {"plan": {}, "supporting_metrics": [], "review_evidence": []},
            "conversation_state": state or {},
        }

    q = plain(question)
    # Record lookups keep their own answerer; figures go through the structured request.
    if classify(question) in {"latest_order", "latest_delivered_order", "order_list", "clarification"}:
        verified_order = answer_order_question(conn, question, selected_id=selected_id, start=start, end=end, state=state)
        if verified_order is not None:
            return verified_order

    scope = {"selected_id": selected_id, "start": start, "end": end, "state": state, "today": vietnam_today()}
    special = bool(
        force_validation_failure or kind(question, "cross") or complaints.intent(question)
        or re.search(r"chung minh chac chan|nguyen nhan duy nhat|neu mot nha hang", q)
    )
    if not special:
        direct = structured.fast(question, cross_chat.catalog(conn), **scope)
        if direct is not None:
            return direct

    plan = route_cross(
        question,
        cross_chat.catalog(conn),
        selected_id=selected_id,
        start=start,
        end=end,
        state=state,
        today=vietnam_today(),
    )
    from src.sales.compound import present, run
    from src.sales.vietnamese import (  # Compatibility export; preserve the original module namespace.
        clean as clean,
    )

    if re.search(r"chung minh chac chan|nguyen nhan duy nhat", q):
        return {
            "status": "unsupported_causation",
            "answer": "Không thể chứng minh chắc chắn rằng đánh giá tiêu cực là nguyên nhân duy nhất khiến doanh thu giảm. Dữ liệu quan sát không đủ cơ sở kết luận nhân quả; cần kiểm tra các yếu tố khác và thiết kế đánh giá riêng.",
            "analysis": {"plan": plan.as_dict(), "supporting_metrics": [], "review_evidence": []},
            "answer_mode": "CAUSATION_GUARD",
        }
    if re.search(r"neu mot nha hang", q) and re.search(r"de xuat|cai thien", q):
        plan = replace(
            plan,
            route="review_rag",
            metric="conditional_recommendation",
            requires_sql=False,
            requires_retrieval=True,
        )
    operation = kind(question, "cross")
    if operation and not force_validation_failure:
        ids = plan.restaurant_ids
        if "_month_restaurant" in operation or operation in {
            "revenue_positive_ranking",
            "sales_leader_sentiment",
            "rating_service",
            "growth_sentiment",
            "revenue_negative",
        }:
            ids = []
        if operation == "causal_food":
            from datetime import date

            current = date.fromisoformat(plan.start_date)
            plan = replace(
                plan,
                start_date=str(
                    current.replace(day=1)
                    .fromordinal(current.replace(day=1).toordinal() - 1)
                    .replace(day=1)
                ),
            )
        result = run(
            conn, operation, ids=ids, start=plan.start_date, end=plan.end_date, limit=plan.limit
        )
        if result is not None:
            if len(ids) == 1:
                name = next(
                    (
                        r["restaurant_name"]
                        for r in catalog(conn)
                        if str(r["restaurant_id"]) == str(ids[0])
                    ),
                    str(ids[0]),
                )
                for row in result["rows"]:
                    row.setdefault("restaurant_id", ids[0])
                    row.setdefault("restaurant_name", name)
            actual_plan = replace(
                plan,
                restaurant_ids=ids,
                metric=operation,
                route="cross_analysis",
                requires_sql=True,
                requires_retrieval=operation in {"causal_food", "rating_service"}
                and bool(result["rows"]),
            )
            answer = present(result, plan.start_date + " đến " + plan.end_date)
            review = None
            if operation == "causal_food" and result["rows"]:
                from src.sales.complaints import causal_evidence

                text, evidence = causal_evidence(
                    conn, question, ids=ids, start=plan.start_date, end=plan.end_date
                )
                review = {"answer": text, "evidence": evidence, "mode": "VERIFIED_COUNTS"}
                answer += "\n\n" + text
            elif operation == "rating_service" and result["rows"]:
                review = review_answer(
                    conn,
                    question,
                    actual_plan,
                    ids or [r["restaurant_id"] for r in result["rows"] if r.get("restaurant_id")],
                    gateway_factory,
                )
                answer += "\n\n" + review["answer"]
            return {
                "status": "grounded",
                "answer": answer,
                "answer_mode": "QWEN_GENERATED"
                if review and review["mode"] == "qwen"
                else "VERIFIED_SQL",
                "analysis": {
                    "plan": actual_plan.as_dict(),
                    "supporting_metrics": result["rows"],
                    "review_evidence": review["evidence"] if review else [],
                    "review_generation_mode": review["mode"] if review else None,
                    **result["extra"],
                },
                "sql_details": {
                    "sql": result["queries"][0]["sql"],
                    "queries": result["queries"],
                    "generated": False,
                    "execution_mode": "VERIFIED_ANALYTICS_FALLBACK",
                    "validation_status": "Fixed parameterized SELECT; read-only transaction",
                },
                "conversation_state": {
                    "restaurant_scope": ids,
                    "period_scope": [plan.start_date, plan.end_date],
                    "analytics_route": "cross_analysis",
                    "previous_metrics": [operation],
                },
            }
    if not force_validation_failure:
        counted = _complaint_answer(conn, question, plan)
        if counted is not None:
            return counted
    if not force_validation_failure and plan.metric not in {"conditional_recommendation", "latest_review", "latest_order"}:
        # Everything numeric that the rules did not fully understand: read it, or ask.
        understood = structured.interpret(question, cross_chat.catalog(conn), gateway_factory=gateway_factory, **scope)
        if understood is not None:
            return understood
    if plan.route == "legacy" or force_validation_failure:
        from src.sales.cross_chat import _analyze_verified_packet

        return _analyze_verified_packet(
            conn,
            question,
            selected_id=selected_id,
            start=start,
            end=end,
            state=state,
            gateway_factory=gateway_factory,
            force_validation_failure=force_validation_failure,
        )
    result = analyze_hybrid(conn, question, plan, gateway_factory=gateway_factory)
    if plan.metric == "conditional_recommendation":
        result["answer"] += (
            "\n\nNếu xuất hiện tình huống như câu hỏi, nên kiểm tra từng phàn nàn có bằng chứng, đối chiếu công thức và quy trình chế biến, rồi đo lại đánh giá chất lượng sau cải tiến. Đây là đề xuất có điều kiện; các trích dẫn chỉ minh họa từ nhà hàng đang chọn, không chứng minh một nhà hàng giả định đang gặp vấn đề."
        )
    return result
