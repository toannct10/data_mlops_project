"""Answer numeric Cross Analysis questions from a structured request and fixed SQL.

Questions the rules fully understand are answered at once. Otherwise the local model
reads the question; if that reading cannot be trusted, the user is asked to rephrase
instead of being given a figure for a different question.
"""

import logging
import re
from datetime import UTC, datetime, timedelta

from src.sales import verify_sql
from src.sales.request_parser import WEAK, parse, problem, settle_average
from src.sales.semantic_plan import plain
from src.sales.vietnamese import LABELS, number, value_text

PHRASES = {
    "delivered_revenue": "doanh thu",
    "total_orders": "tổng số đơn hàng",
    "delivered_orders": "số đơn giao thành công",
    "cancelled_orders": "số đơn bị hủy",
    "refunded_orders": "số đơn hoàn tiền",
    "pending_orders": "số đơn đang chờ",
    "average_order_value": "giá trị trung bình mỗi đơn",
    "cancellation_rate": "tỷ lệ hủy đơn",
    "refund_rate": "tỷ lệ hoàn đơn",
    "cancelled_value": "giá trị đơn bị hủy",
    "refunded_value": "giá trị đơn hoàn tiền",
    "gross_value": "tổng giá trị danh nghĩa",
    "review_count": "số đánh giá",
    "positive_reviews": "số đánh giá tích cực",
    "negative_reviews": "số đánh giá tiêu cực",
    "positive_rate": "tỷ lệ đánh giá tích cực",
    "negative_rate": "tỷ lệ đánh giá tiêu cực",
    "average_rating_10": "điểm đánh giá trung bình",
}
GROUP_NAMES = {"restaurant": "nhà hàng", "month": "tháng", "quarter": "quý", "day": "ngày"}
EXAMPLES = (
    "Doanh thu tháng 5/2026 là bao nhiêu?",
    "Top 3 nhà hàng có doanh thu cao nhất quý 2/2026",
    "So sánh số đơn bị hủy tháng 4/2026 và tháng 5/2026",
    "Tháng nào năm 2026 có nhiều đánh giá tiêu cực nhất?",
)
# Words that change a figure and cannot be expressed by the model's fixed lists.
CONDITIONS = {"khong", "chua", "tru", "ngoai", "tren", "duoi", "hon", "neu", "chang"}
TIME_WORDS = {"tuan", "cuoi", "dau", "giua", "le", "tet", "trua", "chieu"}
# These multi-part analyses already have their own verified answer path.
SPECIAL = re.compile(r"(?:so sanh|trong) (?:ca )?(?:3|ba) (?:quan|nha hang)")


def run_sql(statement):
    from src.sales.cross_sql import analytical_connection, execute

    with analytical_connection("postgres") as (conn, dialect, _tables):
        return execute(conn, statement, dialect)


def handles(parsed, question):
    return not (parsed.qualitative or parsed.latest or SPECIAL.search(plain(question)))


def scope_text(request, catalog):
    names = {str(r["restaurant_id"]): r["restaurant_name"] for r in catalog}
    if request.restaurant_ids:
        return ", ".join(f"{names.get(r, r)} (mã {r})" for r in request.restaurant_ids)
    return "toàn bộ hệ thống"


def period_text(request):
    joined = " so với ".join(p.label() for p in reversed(request.periods)) if request.calculation == "compare" \
        else ", ".join(p.label() for p in request.periods)
    if request.default_period:
        joined += " (theo khoảng ngày đang chọn trên trang)"
    elif request.assumed_year:
        joined += f" (câu hỏi không nêu năm nên dùng năm {request.assumed_year})"
    return joined


UNIT_NAMES = {"day": "ngày", "month": "tháng", "quarter": "quý", "restaurant": "nhà hàng"}


def per_text(request):
    return " ".join("mỗi " + UNIT_NAMES[u] for u in sorted(request.average, key=lambda u: u != "restaurant"))


def metric_label(request, metric):
    label = LABELS.get(metric, metric)
    return f"{label} trung bình {per_text(request)}" if request.average else label


def reading_text(request, catalog):
    parts = [", ".join(metric_label(request, m) for m in request.metrics), scope_text(request, catalog),
             period_text(request)]
    if request.group != "none":
        parts.append("theo " + GROUP_NAMES[request.group])
    if request.order != "none":
        parts.append(("cao nhất" if request.order == "highest" else "thấp nhất") + f", lấy {request.limit or 1}")
    if request.calculation == "share":
        parts.append("tính tỷ trọng trên toàn hệ thống")
    if request.threshold:
        what = "đơn" if request.threshold[0] == "total_orders" else "đánh giá"
        word = "trên" if request.threshold[1] == ">" else "từ"
        parts.append(f"chỉ tính nhóm có {word} {request.threshold[2]} {what}")
    return "Tôi hiểu bạn hỏi: " + " · ".join(parts) + "."


def canonical_question(request):
    """A wording of ``request`` that the rules understand without the model."""
    metrics = " và ".join(PHRASES[m] for m in request.metrics[:2]) or "doanh thu"
    if request.average:
        metrics += " trung bình " + per_text(request)
    when = " và ".join(
        p.label().replace("từ ", "từ ngày ", 1).replace(" đến ", " đến ngày ") if p.label().startswith("từ ")
        else p.label() for p in request.periods)
    who = "".join(f" của nhà hàng {r}" for r in request.restaurant_ids[:1])
    if request.order != "none" and request.group != "none":
        side = "cao" if request.order == "highest" else "thấp"
        return f"{GROUP_NAMES[request.group].capitalize()} nào{who} có {metrics} {side} nhất {when}?"
    if request.group != "none":
        return f"{metrics.capitalize()} theo {GROUP_NAMES[request.group]}{who} {when}?"
    if request.calculation == "compare":
        return f"So sánh {metrics}{who} {when}?"
    return f"{metrics.capitalize()}{who} {when} là bao nhiêu?"


def clarify(request, catalog, reason, *, attempts=None):
    lines = [f"Tôi chưa chắc hiểu đúng câu hỏi này nên không đưa ra số liệu: {reason}."]
    if request.metrics and not problem(request):
        lines.append("Phần tôi hiểu được: " + reading_text(request, catalog).removeprefix("Tôi hiểu bạn hỏi: "))
        lines.append("Nếu đúng ý bạn, hãy hỏi: “" + canonical_question(request) + "”")
    else:
        lines.append("Bạn có thể hỏi theo các mẫu sau:\n" + "\n".join(f"- {e}" for e in EXAMPLES))
    return {
        "status": "clarification",
        "answer": "\n\n".join(lines),
        "answer_mode": "CLARIFICATION",
        "analysis": {"plan": {}, "supporting_metrics": [], "review_evidence": [], "understanding": attempts},
        "conversation_state": {},
    }


# The model may only group or rank when the question carries a word asking for it.
CUES = {
    "restaurant": r"\b(?:quan|nha hang|tiem|cho|ai|ben|don vi)\b",
    "month": r"\bthang\b|\b(?:luc|khi|thoi diem|dot) nao\b|dien bien",
    "quarter": r"\bquy\b",
    "day": r"\b(?:ngay|hom)\b",
}
RANKING = r"\bnhat\b|\btop\b|dung dau|dan dau|cuoi bang|dung cuoi|\bvo dich\b"
COMPARING = r"\bso\b|\bhon\b|\bkem\b|\bkhac\b|chenh|thay doi|\btang\b|\bgiam\b|\bvoi\b"
# The same subject counted in records and in money.
IN_MONEY = {"cancelled_orders": "cancelled_value", "refunded_orders": "refunded_value",
            "total_orders": "delivered_revenue", "delivered_orders": "delivered_revenue"}


def merge(parsed, reading, question):
    """Combine the model's reading with what the rules found; the rules win where they spoke."""
    request = parsed.request
    q = plain(question)
    if re.search(r"\btien\b|gia tri", q):
        request.metrics = [IN_MONEY[m] if IN_MONEY.get(m) in reading.metrics else m for m in request.metrics]
    strong = [m for m in request.metrics if m not in WEAK]
    if strong:
        extra = [m for m in reading.metrics if m not in strong] if len(strong) < len(request.metrics) else []
        request.metrics = strong + extra
    else:
        request.metrics = list(dict.fromkeys(reading.metrics))
    one_month = len(request.periods) == 1 and (request.periods[0].end - request.periods[0].start).days < 31
    if (
        request.group == "none" and reading.group_by != "none" and re.search(CUES[reading.group_by], q)
        and not (one_month and reading.group_by in ("month", "quarter"))
    ):
        request.group = reading.group_by
        if request.group == "restaurant" and not request.explicit_restaurants:
            request.restaurant_ids = []
    if request.order == "none" and request.group != "none" and re.search(RANKING, q):
        request.order = reading.order
    if request.calculation == "value" and (reading.calculation != "compare" or re.search(COMPARING, q)):
        request.calculation = reading.calculation
    if request.calculation == "share" and request.group == "none" and not request.restaurant_ids:
        request.calculation = "value"
    if request.group in request.average:
        request.group, request.order = "none", "none"
    return settle_average(request)


def missing_months(request, rows):
    """Months of a month-by-month listing that have no record and so no row."""
    if request.group != "month" or request.order != "none" or request.calculation != "value" or request.threshold:
        return []
    listed = {str(row.get("period"))[:7] for row in rows}
    wanted = [piece.start for piece in verify_sql.segments(request)]
    return [f"tháng {day.month}/{day.year}" for day in wanted if f"{day:%Y-%m}" not in listed]


def present(request, rows, catalog):
    first = verify_sql.result_name(request, request.metrics[0])
    shown = [m for m in verify_sql.columns(request.metrics) if rows and m in rows[0]]
    if request.average:
        shown = [verify_sql.result_name(request, m) for m in shown]
    names = {str(r["restaurant_id"]): r["restaurant_name"] for r in catalog}

    def label(row):
        parts = []
        if row.get("restaurant_id") is not None:
            parts.append(f"{row.get('restaurant_name') or names.get(str(row['restaurant_id']), '')} (mã {row['restaurant_id']})")
        if row.get("period") is not None:
            text = str(row["period"])
            if request.group == "month":
                parts.append(f"tháng {int(text[5:7])}/{text[:4]}")
            elif request.group == "quarter":
                parts.append(f"quý {(int(text[5:7]) - 1) // 3 + 1}/{text[:4]}")
            else:
                parts.append(f"ngày {text[8:10]}/{text[5:7]}/{text[:4]}")
        if row.get("period_start") is not None:
            match = next((p for p in request.periods if str(p.start) == str(row["period_start"])[:10]), None)
            parts.append(match.label() if match else str(row["period_start"]))
        return " · ".join(parts)

    def title(name):
        metric = name.removeprefix("average_") if request.average else name
        return metric_label(request, metric)

    def amount(name, value):
        metric = name.removeprefix("average_") if request.average else name
        if not request.average or value is None:
            return value_text(metric, value)
        if metric.endswith(("revenue", "value")):
            return value_text(metric, round(value))
        return number(value, 2)

    def total_of(row, name):
        """"(tong ... / n thang)" so the division can be checked by hand."""
        if not request.average:
            return ""
        metric = name.removeprefix("average_")
        return f" (tổng {value_text(metric, row.get(metric))}, chia cho {row.get('average_divisor')})"

    def facts(row):
        return "; ".join(f"{title(m)} {amount(m, row.get(m))}{total_of(row, m)}" for m in shown)

    notes = []
    floor = verify_sql.floor_for(request)
    if floor:
        notes.append(f"Chỉ xếp hạng nhóm có ít nhất {floor[1]} {'đơn' if floor[0] == 'orders' else 'đánh giá hợp lệ'} để tỷ lệ có ý nghĩa.")
    if any(m in ("positive_reviews", "negative_reviews", "positive_rate", "negative_rate") for m in request.metrics):
        notes.append("Cảm xúc đánh giá là nhãn do mô hình PhoBERT suy luận.")
    if request.average:
        if any(u != "restaurant" for u in request.average):
            notes.append("Trung bình theo thời gian được chia cho số ngày, tháng hoặc quý trên lịch trong kỳ.")
            partial = any(p.start.day != 1 or (p.end + timedelta(days=1)).day != 1 for p in request.periods)
            if partial and set(request.average) & {"month", "quarter"}:
                notes.append("Kỳ này có tháng hoặc quý chưa trọn nên mức trung bình có thể thấp hơn thực tế.")
        if "restaurant" in request.average:
            notes.append("Trung bình mỗi nhà hàng chỉ chia cho các nhà hàng có bản ghi trong kỳ.")
        notes.append("Nếu bạn muốn giá trị của một đơn hàng, hãy hỏi “giá trị trung bình mỗi đơn”.")
    if "delivered_revenue" in request.metrics:
        notes.append("Doanh thu chỉ tính đơn giao thành công.")
    if not rows or all(not row.get("matched_records") and "matched_records" in row for row in rows):
        return "Không có bản ghi phù hợp trong phạm vi này, nên không có số liệu để trả lời.", notes
    if missing := missing_months(request, rows):
        notes.append("Không có bản ghi nào trong " + ", ".join(missing[:12]) + " nên các tháng này không được liệt kê.")

    if request.calculation == "share":
        lines = [f"- {label(r)}: {amount(first, r[first])}, chiếm {number(r['share_percent'] or 0, 2)}%" for r in rows]
        total = rows[0]["system_total"]
        head = (f"Tổng cộng {number(rows[0]['combined_share_percent'] or 0, 2)}% trên toàn hệ thống "
                f"({title(first)} toàn hệ thống: {amount(first, total)}).")
        return head + "\n\n" + "\n".join(lines), notes
    if request.calculation == "compare" and len(request.periods) > 1:
        lines = []
        for row in rows:
            line = f"- {label(row)}: {facts(row)}"
            if row.get("change_value") is not None:
                change = row["change_value"]
                direction = "tăng" if change > 0 else "giảm" if change < 0 else "không đổi"
                unit = (number(abs(change) * 100, 2) + " điểm phần trăm") if first.endswith("rate") else amount(first, abs(change))
                line += f" → {title(first)} {direction} {unit}"
                if row.get("change_percent") is not None:
                    line += f" ({number(row['change_percent'], 2)}%)"
            lines.append(line)
        if len({str(r.get("period_start")) for r in rows}) < len(request.periods):
            notes.append("Có mốc thời gian không có bản ghi nên không so sánh đủ.")
        return "\n".join(lines), notes
    if request.calculation == "compare" and len(rows) == 2:
        a, b = rows
        gap = abs((a[first] or 0) - (b[first] or 0))
        higher = a if (a[first] or 0) >= (b[first] or 0) else b
        unit = (number(gap * 100, 2) + " điểm phần trăm") if first.endswith("rate") else amount(first, gap)
        lines = [f"- {label(r)}: {facts(r)}" for r in rows]
        return f"{label(higher)} cao hơn {unit} về {title(first)}.\n\n" + "\n".join(lines), notes
    if len(rows) == 1 and not label(rows[0]):
        return "\n".join(f"- {title(m).capitalize()}: {amount(m, rows[0].get(m))}{total_of(rows[0], m)}" for m in shown), notes
    ranked = request.order != "none"
    lines = [f"{r['rank_position']}. {label(r)}: {facts(r)}" if ranked else f"- {label(r)}: {facts(r)}" for r in rows[:36]]
    if ranked and len(rows) > (request.limit or 1):
        notes.append(f"Có {len(rows)} kết quả đồng hạng.")
    if len(rows) > 36:
        notes.append(f"Hiển thị 36 trong {len(rows)} dòng; bảng bên dưới có đủ.")
    return "\n".join(lines), notes


def execute(request, catalog, *, source, runner=None, usage=None):
    from src.sales.queries import jsonable

    if request.group == "restaurant" and request.order == "none" and request.calculation == "value" \
            and not request.restaurant_ids:
        request.order, request.limit = "highest", request.limit or 10
    statement = verify_sql.build(request)
    rows = jsonable((runner or run_sql)(statement))
    body, notes = present(request, rows, catalog)
    parts = [reading_text(request, catalog), body]
    if source == "model":
        notes.insert(0, "Câu hỏi được mô hình Qwen diễn giải; nếu cách hiểu ở trên chưa đúng, hãy hỏi lại rõ hơn.")
    if notes:
        parts.append(" ".join(notes))
    start = min(p.start for p in request.periods)
    end = max(p.end for p in request.periods)
    # What "that restaurant" refers to after a ranking: the restaurants that were listed.
    leaders = [str(r["restaurant_id"]) for r in rows if r.get("rank_position") and r.get("restaurant_id") is not None]
    plan = {
        "route": "structured", "metric": request.metrics[0], "metrics": request.metrics,
        "dimension": request.group, "order": request.order, "limit": request.limit,
        "calculation": request.calculation, "average_per": list(request.average),
        "restaurant_ids": request.restaurant_ids,
        "start_date": str(start), "end_date": str(end),
        "periods": [[str(p.start), str(p.end)] for p in request.periods],
        "understood_by": "Qwen" if source == "model" else "rules",
    }
    return {
        "status": "grounded",
        "answer": "\n\n".join(parts),
        "answer_mode": "QWEN_UNDERSTOOD" if source == "model" else "VERIFIED_SQL",
        "analysis": {
            "plan": plan,
            "supporting_metrics": rows,
            "review_evidence": [],
            "freshness": {"structured_source": "PostgreSQL (chỉ đọc)", "checked_at_utc": datetime.now(UTC).isoformat()},
            **({"model_usage": usage} if usage else {}),
        },
        "sql_details": {
            "sql": statement,
            "generated": False,
            "backend": "PostgreSQL",
            "execution_mode": "STRUCTURED_REQUEST",
            "validation_status": "Câu SQL hiển thị chính là câu đã chạy bằng tài khoản chỉ đọc",
            "verify": {"postgres": statement, "snowflake": verify_sql.for_snowflake(statement)},
        },
        "conversation_state": {
            "restaurant_scope": (request.restaurant_ids or leaders)[:20],
            "period_scope": [str(start), str(end)],
            "analytics_route": "structured",
            "analytics_dimension": request.group,
            "previous_metrics": request.metrics,
            "previous_intent": f"structured:{request.order}:{request.calculation}:{request.limit or ''}"
                               f":{'+'.join(request.average)}",
        },
    }


def _parse(question, catalog, **scope):
    from src.sales.text_to_sql import unsafe_request

    if unsafe_request(question) or not question.strip() or len(question) > 2000:
        raise ValueError("Chỉ chấp nhận câu hỏi đọc dữ liệu tối đa 2.000 ký tự.")
    return parse(question, catalog, **scope)


def fast(question, catalog, *, runner=None, **scope):
    """Answer at once when the rules account for every word of the question."""
    parsed = _parse(question, catalog, **scope)
    if not (handles(parsed, question) and parsed.confident):
        return None
    return execute(parsed.request, catalog, source="rules", runner=runner)


def interpret(question, catalog, *, runner=None, gateway_factory=None, **scope):
    """Handle a numeric question the rules did not fully understand, or return None."""
    parsed = _parse(question, catalog, **scope)
    if not handles(parsed, question):
        return None
    state = scope.get("state") or {}
    if parsed.request.follow_up and not parsed.request.metrics and state.get("analytics_route") != "structured":
        return None  # Follow-up inside an older conversation type.
    if parsed.confident:
        return execute(parsed.request, catalog, source="rules", runner=runner)
    request = parsed.request
    if parsed.unsupported:
        return clarify(request, catalog, parsed.unsupported)
    unclear = sorted(set(parsed.unknown) & (CONDITIONS | TIME_WORDS))
    if unclear or any(any(c.isdigit() for c in word) for word in parsed.unknown):
        return clarify(request, catalog, "câu hỏi có điều kiện, mốc thời gian hoặc con số mà tôi chưa xử lý được")
    from src.sales.understanding import read_question

    try:
        reading, usage = read_question(question, gateway_factory)
    except Exception as error:
        logging.getLogger(__name__).warning("Question reading failed: %s", type(error).__name__)
        busy = "model_busy" in str(error)
        return clarify(request, catalog, "mô hình đọc hiểu đang bận, vui lòng thử lại sau ít phút" if busy
                       else "mô hình đọc hiểu hiện không sẵn sàng")
    attempt = reading.model_dump()
    if not reading.supported:
        return clarify(request, catalog, "dữ liệu đơn hàng và đánh giá không trả lời được câu này", attempts=attempt)
    request = merge(parsed, reading, question)
    if reason := problem(request):
        return clarify(request, catalog, reason, attempts=attempt)
    return execute(request, catalog, source="model", runner=runner, usage=usage)
