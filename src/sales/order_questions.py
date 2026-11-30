"""Single-order intents and simple verified facts, before aggregate/LLM routing."""

import re
from datetime import UTC, date, datetime, timedelta

from src.sales.queries import jsonable, vietnam_today
from src.sales.semantic_plan import plain


def classify(question):
    q = plain(question)
    if re.search(r"review|danh gia|phan nan|chat luong|sentiment|tuong quan|so sanh|xu huong", q):
        return None
    latest = re.search(r"gan day nhat|gan nhat|vua dat|moi nhat|latest|most recent", q)
    # Rankings, comparisons, shares, conditions and multi-period questions are aggregates
    # that the analytical answerers handle; a single number here would be wrong.
    compound = re.search(
        r"nhat|tang|giam|truoc|\bsau\b|\btop\b|\bquy\b|cao hon|thap hon|nhieu hon|it hon|so voi|phan tram|%"
        r"|chiem|dong gop|ty le|loai bo|\bnhung\b|\btheo\b|thang nao|nha hang nao|quan nao|(?<!bao )(?:nhieu|it) don"
        r"|thang \d{1,2}\D+thang \d{1,2}", q)
    if compound and not latest:
        return None
    if re.search(r"\bdon\b|\border\b", q) and re.search(
        r"gan day nhat|gan nhat|vua dat|moi nhat|latest|most recent", q
    ):
        return (
            "latest_delivered_order"
            if re.search(r"giao thanh cong|hoan thanh|da giao|delivered", q)
            else "latest_order"
        )
    if re.search(r"gia tri trung binh.*don|aov|average order value", q):
        return "average_order_value"
    if re.search(r"bao nhieu don.*huy|bao nhieu.*don.*huy|don.*bi huy", q):
        return "cancelled_orders"
    if re.search(r"don.*dang cho|don pending", q):
        return "pending_orders"
    if re.search(r"bao nhieu don|so luong don|so don|tong cong.*don", q):
        if re.search(r"giao thanh cong|hoan thanh|da giao|don giao|delivered", q):
            return "delivered_orders"
        return "order_count"
    if re.search(r"doanh thu", q) and not re.search(r"nhat|tang|giam|theo|truoc|sau|top|quy", q):
        return "delivered_revenue"
    if re.search(r"don.*khoang ngay", q):
        return "order_list"
    if q in {"gia bao nhieu", "bao nhieu tien", "don nao", "gia don hang"}:
        return "clarification"
    return None


def period(question, today, start=None, end=None):
    q = plain(question)
    if "hom nay" in q:
        return today, today + timedelta(days=1)
    interval = re.search(
        r"(?:ngay\s*)?(\d{1,2})\s*(?:den|-)\s*(\d{1,2})/(\d{1,2})(?:/(20\d{2}))?", q
    )
    if interval:
        first, last, month, year = interval.groups()
        return date(int(year or today.year), int(month), int(first)), date(
            int(year or today.year), int(month), int(last)
        ) + timedelta(days=1)
    month = re.search(r"thang\s+(\d{1,2})(?:\s*(?:/|nam)?\s*(20\d{2}))?", q)
    if month or "thang nay" in q:
        m, y = (int(month[1]), int(month[2] or today.year)) if month else (today.month, today.year)
        if not 1 <= m <= 12:
            raise ValueError("Tháng không hợp lệ: tháng phải từ 1 đến 12.")
        first = date(y, m, 1)
        return first, (first.replace(day=28) + timedelta(days=4)).replace(day=1)
    return (
        date.fromisoformat(str(start)) if start else None,
        date.fromisoformat(str(end)) + timedelta(days=1) if end else None,
    )


def answer(conn, question, *, selected_id=None, start=None, end=None, today=None, state=None):
    metric = classify(question)
    if metric is None:
        return None
    from src.sales.text_to_sql import unsafe_request

    if unsafe_request(question) or len(question) > 2000:
        raise ValueError("Chỉ chấp nhận câu hỏi đọc dữ liệu tối đa 2.000 ký tự.")
    today = today or vietnam_today()
    q = plain(question)
    first, last = period(question, today, start, end)
    if first and last and first >= last:
        raise ValueError("Khoảng ngày không hợp lệ.")
    from src.sales.cross_repository import catalog
    from src.sales.question_scope import explicit_restaurants

    names = catalog(conn)
    ids = explicit_restaurants(question, names)
    follow_up = bool(re.match(r"con |vay |what about|and ", q))
    prior = state or {}
    if not ids and follow_up:
        valid = {str(r["restaurant_id"]) for r in names}
        ids = [str(rid) for rid in prior.get("restaurant_scope", []) if str(rid) in valid]
        if (
            not re.search(r"thang|ngay|hom nay|20\d{2}", q)
            and len(prior.get("period_scope", [])) == 2
        ):
            first, last = period(question, today, *prior["period_scope"])
    whole_system = bool(re.search(r"toan (bo )?(he thong|nen tang)|ca he thong|toan bo cac (quan|nha hang)", q))
    if (
        not ids
        and not whole_system
        and selected_id
        and (not metric.startswith("latest") or re.search(r"quan nay|nha hang nay|don cua quan", q))
    ):
        ids = [str(selected_id)]
    where, args = [], []
    if ids:
        where.append("o.restaurant_id=ANY(%s)")
        args.append(ids)
    if first:
        where.append("d.calendar_date >= %s")
        args.append(first)
    if last:
        where.append("d.calendar_date < %s")
        args.append(last)
    if metric == "latest_delivered_order":
        where.append("UPPER(o.order_status)='DELIVERED'")
    condition = " WHERE " + " AND ".join(where) if where else ""
    base = " FROM fact_order o JOIN dim_date d USING(date_key) JOIN dim_sales_restaurant r USING(restaurant_id)"
    if metric.startswith("latest") or metric == "order_list":
        stamp = (
            "COALESCE(o.delivered_at,o.created_at)"
            if metric == "latest_delivered_order"
            else "o.created_at"
        )
        limit = 20 if metric == "order_list" else 1
        sql = (
            "SELECT o.order_id,o.restaurant_id,r.restaurant_name,o.order_status,COALESCE(o.total_amount,o.sales_amount) AS total_amount,o.created_at,o.delivered_at"
            + base
            + condition
            + f" ORDER BY {stamp} DESC NULLS LAST,o.order_id DESC LIMIT {limit}"
        )
    else:
        expressions = {
            "order_count": "COUNT(*)",
            "cancelled_orders": "COUNT(*) FILTER(WHERE UPPER(o.order_status)='CANCELLED')",
            "pending_orders": "COUNT(*) FILTER(WHERE UPPER(o.order_status)='PENDING')",
            "delivered_orders": "COUNT(*) FILTER(WHERE UPPER(o.order_status)='DELIVERED')",
            "delivered_revenue": "SUM(COALESCE(o.total_amount,o.sales_amount)) FILTER(WHERE UPPER(o.order_status)='DELIVERED')",
            "average_order_value": "AVG(COALESCE(o.total_amount,o.sales_amount)) FILTER(WHERE UPPER(o.order_status)='DELIVERED')",
        }
        sql = (
            "SELECT "
            + expressions.get(metric, "COUNT(*)")
            + " AS value,COUNT(*) AS matched_orders"
            + base
            + condition
        )
    if metric == "clarification":
        data, status, text = (
            [],
            "clarification",
            "Bạn muốn hỏi đơn mới nhất, một mã đơn cụ thể hay doanh thu trong kỳ nào?",
        )
    else:
        cursor = conn.execute(sql, tuple(args))
        data = [
            dict(zip((c.name for c in cursor.description), row, strict=True))
            for row in cursor.fetchall()
        ]
        status = (
            "ok"
            if data
            and (metric.startswith("latest") or metric == "order_list" or data[0]["matched_orders"])
            else "no_data"
        )
        if status == "no_data":
            text = "Không đủ dữ liệu: không có đơn phù hợp trong phạm vi được hỏi."
        elif metric.startswith("latest"):
            row = data[0]
            amount = f"{row['total_amount']:,.0f}".replace(",", ".")
            text = f"Đơn đã xác minh {row['order_id']} · {row['restaurant_name']} · {row['order_status']}: {amount} VND."
        elif metric == "order_list":
            text = "Các đơn đã xác minh trong kỳ: " + "; ".join(
                f"{r['order_id']}: {r['total_amount']:,.0f} VND" for r in data
            )
        elif data[0]["value"] is None:
            status, text = "no_data", "Không có đơn DELIVERED phù hợp để tính chỉ số này."
        else:
            unit = "VND" if metric in {"delivered_revenue", "average_order_value"} else "đơn"
            value = f"{data[0]['value']:,.0f}".replace(",", ".")
            labels = {
                "order_count": "Tổng số đơn hàng",
                "delivered_orders": "Số đơn giao thành công",
                "cancelled_orders": "Đơn bị hủy",
                "pending_orders": "Đơn đang chờ",
                "delivered_revenue": "Doanh thu từ đơn giao thành công",
                "average_order_value": "Giá trị trung bình mỗi đơn giao thành công",
            }
            # Always say whose number this is and for which period.
            who = ", ".join(
                f"{r['restaurant_name']} (mã {r['restaurant_id']})" for r in names if str(r["restaurant_id"]) in ids
            ) or "Toàn bộ hệ thống"
            if first and last:
                span = f"từ {first} đến {last - timedelta(days=1)}"
            else:
                span = "toàn bộ bản ghi đang lưu"
            text = f"{who}, {span}: {labels[metric].lower()} là {value} {unit}."
    checked = datetime.now(UTC).isoformat()
    details = {
        "sql": sql if metric != "clarification" else None,
        "parameters": jsonable(args),
        "tables_used": ["fact_order", "dim_date", "dim_sales_restaurant"],
        "backend": "PostgreSQL",
        "execution_mode": "DETERMINISTIC_FALLBACK",
        "generated": False,
        "validation_status": "Parameterized SELECT-only template",
    }
    plan = {
        "intent": metric,
        "metric": metric,
        "aggregation": "NONE" if metric.startswith("latest") else metric,
        "restaurant_ids": ids,
        "start_date": str(first or "Toàn bộ dữ liệu"),
        "end_date": str(last - timedelta(days=1)) if last else str(today),
        "year_resolution": "Ngày Việt Nam / năm trong câu hỏi hoặc phạm vi đã chọn",
    }
    return {
        "route": "SALES_SQL",
        "status": status,
        "answer": text,
        "source": "PostgreSQL verified SELECT",
        "sql_facts": jsonable(data),
        "display_rows": jsonable(data),
        "query_plan": plan,
        "execution_mode": "DETERMINISTIC_FALLBACK",
        "answer_mode": "VERIFIED_SQL",
        "sql_details": details,
        "review_evidence": [],
        "conversation_state": {
            "restaurant_scope": ids,
            "period_scope": [str(first), str(last - timedelta(days=1))] if first and last else [],
            "previous_intent": metric,
        },
        "analysis": {
            "plan": plan,
            "supporting_metrics": jsonable(data),
            "review_evidence": [],
            "freshness": {"structured_source": "PostgreSQL", "checked_at_utc": checked},
        },
    }
