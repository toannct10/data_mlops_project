"""Attach a checking statement to answers produced outside the structured path.

The statement is built independently of the code that computed the answer, run with the
read-only account and compared figure by figure, so the page can say whether it matches.
"""

import logging
import math
import re
from datetime import date

from src.sales import verify_sql
from src.sales.periods import Period, month_end
from src.sales.request_parser import METRICS, Request

ALIASES = {"rating_10": "average_rating_10", "aov": "average_order_value"}
RECORD_COLUMNS = "order_id, restaurant_id, restaurant_name, order_status, total_amount, order_date, created_at"


def _dates(start, end):
    try:
        return date.fromisoformat(str(start)[:10]), date.fromisoformat(str(end)[:10])
    except ValueError:
        return date(2000, 1, 1), date(2099, 12, 31)


def _key(row, group):
    parts = []
    if "restaurant" in group:
        parts.append(str(row.get("restaurant_id")))
    if "month" in group:
        parts.append(str(row.get("period") or row.get("period_start"))[:7])
    return tuple(parts)


def _close(a, b):
    try:
        return math.isclose(float(a or 0), float(b or 0), rel_tol=1e-9, abs_tol=1e-6)
    except (TypeError, ValueError):
        return str(a) == str(b)


def compare(shown, checked, group):
    """Count figures of the shown rows that the checking rows reproduce."""
    index = {_key(row, group): row for row in checked}
    total = matched = 0
    for row in shown:
        other = index.get(_key(row, group))
        for name, value in row.items():
            metric = ALIASES.get(name, name)
            if metric not in METRICS and metric not in ("eligible_reviews",):
                continue
            total += 1
            if other is not None and metric in other and _close(value, other[metric]):
                matched += 1
    return matched, total


def rows_request(rows, *, operation, start, end, scope=()):
    """The checking request for result rows that carry ordinary metric columns."""
    metrics = list(dict.fromkeys(
        ALIASES.get(k, k) for row in rows for k in row if ALIASES.get(k, k) in METRICS))
    growth = any("first_revenue" in row for row in rows)
    if growth:
        metrics = ["delivered_revenue"]
        if any("first_negative_rate" in row for row in rows):
            metrics.append("negative_rate")
    if not metrics:
        return None, ""
    first, last = _dates(start, end)
    ids = list(dict.fromkeys(str(r["restaurant_id"]) for r in rows if r.get("restaurant_id") is not None))
    ids = ids or list(scope)
    monthly = any(r.get("period") is not None for r in rows)
    request = Request(metrics=metrics, periods=[Period(first, last)])
    if operation.startswith(("worst_month", "positive_month")):
        # Every month is listed so that the chosen one can be seen to be the extreme.
        counted = "negative_reviews" if operation.startswith("worst") else "positive_reviews"
        if "_restaurant" in operation:
            months = sorted({str(r["period"])[:7] for r in rows})
            request.periods = [
                Period(date.fromisoformat(m + "-01"), month_end(int(m[:4]), int(m[5:]))) for m in months]
            request.group, request.restaurant_ids = "restaurant_month", ids
            return request, "restaurant_month"
        request.metrics = [counted] + [m for m in metrics if m != counted]
        request.group, request.restaurant_ids = "month", ids if len(ids) == 1 else []
        return request, "month"
    if growth:
        months = sorted({r[k] for r in rows for k in ("first_period", "second_period") if r.get(k)})
        request.periods = [Period(date.fromisoformat(m + "-01"), month_end(int(m[:4]), int(m[5:]))) for m in months]
        request.group, request.restaurant_ids = "restaurant_month", ids
        return request, "restaurant_month"
    request.restaurant_ids = ids if len(ids) <= 100 else []
    group = "restaurant" if any(r.get("restaurant_id") is not None for r in rows) else ""
    if monthly and len(ids) <= 1:
        group = "month"
    elif monthly:
        group = "restaurant_month"
    elif operation == "sales_leader_sentiment":
        # Rank every restaurant by revenue again, so the choice of leader is checked too.
        request.metrics = ["delivered_revenue"] + [m for m in metrics if m != "delivered_revenue"]
        request.restaurant_ids, request.order, request.limit = [], "highest", 1
    request.group = group or "none"
    return request, group


def _growth_rows(rows):
    shaped = []
    for row in rows:
        for which in ("first", "second"):
            item = {"restaurant_id": row["restaurant_id"], "period": row[f"{which}_period"],
                    "delivered_revenue": row[f"{which}_revenue"]}
            if f"{which}_negative_rate" in row:
                item["negative_rate"] = row[f"{which}_negative_rate"]
            shaped.append(item)
    return shaped


def aspect_statement(ids, start, end, *, aspects=None, by_sentiment=False):
    column = "LOWER(a.sentiment)" if by_sentiment else "a.aspect"
    name = "sentiment" if by_sentiment else "aspect"
    first, last = _dates(start, end)
    where = [f"r.review_date BETWEEN DATE '{first}' AND DATE '{last}'", "r.is_valid_sentiment"]
    if ids:
        where.append("r." + verify_sql.restaurant_filter(ids))
    if aspects:
        where.append("a.aspect IN (" + ", ".join(map(verify_sql.quoted, aspects)) + ")")
    if not by_sentiment:
        where.append("LOWER(a.sentiment) = 'negative'")
    return (
        f"SELECT {column} AS {name}, COUNT(DISTINCT r.review_id) AS reviews\n"
        f"FROM ai_cross.reviews r\nJOIN {verify_sql.ASPECT_TABLE} a ON a.review_id = r.review_id\n"
        "WHERE " + "\n  AND ".join(where) + f"\nGROUP BY {column}\nORDER BY reviews DESC, {name}\nLIMIT 100"
    )


def _aspect_check(rows, ids, start, end, operation):
    """Checking statement and comparison for complaint and price answers, or None."""
    from src.sales.complaints import PRICE_ASPECTS

    if rows and "aspect" in rows[0]:
        def check(found):
            index = {r["aspect"]: r["reviews"] for r in found}
            pairs = [(r.get("labelled", r.get("reviews")), index.get(r["aspect"])) for r in rows]
            return sum(_close(a, b) for a, b in pairs), len(pairs)

        note = "Số theo nhãn gốc của mô hình, trước khi loại đánh giá chỉ nói về việc hủy đơn."
        return aspect_statement(ids, start, end), check, note
    if rows and any(k.startswith("price_") for k in rows[0]):
        def check(found):
            index = {r["sentiment"]: r["reviews"] for r in found}
            pairs = [(v, index.get(k.removeprefix("price_"))) for k, v in rows[0].items()]
            return sum(_close(a, b) for a, b in pairs), len(pairs)

        return aspect_statement(ids, start, end, aspects=PRICE_ASPECTS, by_sentiment=True), check, None
    if rows and operation == "aspect_comparison":
        def check(found):
            index = {r["aspect"]: r["reviews"] for r in found}
            pairs = [(rows[0].get("food_complaints"), index.get("FOOD#QUALITY", 0)),
                     (rows[0].get("service_complaints"), index.get("SERVICE#GENERAL", 0))]
            return sum(_close(a, b) for a, b in pairs), len(pairs)

        return aspect_statement(ids, start, end, aspects=["FOOD#QUALITY", "SERVICE#GENERAL"]), check, None
    return None


def build(result):
    """Return ``(statement, check, note)`` for a result, or None."""
    analysis = result.get("analysis") or {}
    plan = analysis.get("plan") or {}
    rows = analysis.get("supporting_metrics") or result.get("sql_facts") or []
    state = result.get("conversation_state") or {}
    period = state.get("period_scope") or [plan.get("start_date"), plan.get("end_date")]
    start, end = (plan.get("start_date") or period[0]), (plan.get("end_date") or period[-1])
    ids = [str(r) for r in plan.get("restaurant_ids") or state.get("restaurant_scope") or []]
    operation = str(plan.get("metric") or plan.get("intent") or "")
    packet = result.get("evidence_packet")
    if packet:
        facts = [f for f in packet["facts"] if f["metric"] in ("delivered_revenue", "delivered_orders")
                 and re.fullmatch(r"20\d\d-\d\d(-01)?", f["period"])]
        if not facts:
            return None
        shaped = {}
        for fact in facts:
            item = shaped.setdefault((fact["restaurant_id"], fact["period"][:7]),
                                     {"restaurant_id": fact["restaurant_id"], "period": fact["period"][:7]})
            item[fact["metric"]] = fact["value"]
        rows = list(shaped.values())
        start, end = packet["plan"]["start_date"], packet["plan"]["end_date"]
        operation = "packet"
    if not rows:
        return None
    if "order_id" in rows[0]:
        listed = ", ".join(verify_sql.quoted(r["order_id"]) for r in rows[:50])
        statement = f"SELECT {RECORD_COLUMNS}\nFROM ai_cross.orders\nWHERE order_id IN ({listed})\nORDER BY created_at DESC\nLIMIT 50"

        def check(found):
            index = {str(r["order_id"]): r for r in found}
            pairs = [(r.get("total_amount"), index.get(str(r["order_id"]), {}).get("total_amount")) for r in rows[:50]]
            return sum(b is not None and _close(a, b) for a, b in pairs), len(pairs)

        return statement, check, None
    if "review_id" in rows[0]:
        return None
    aspect = _aspect_check(rows, ids, start, end, operation)
    if aspect:
        return aspect
    if operation == "rating_service":
        rows = [{k: v for k, v in r.items() if k != "service_complaints"} for r in rows]
    request, group = rows_request(rows, operation=operation, start=start, end=end, scope=ids)
    if request is None:
        return None
    shown = _growth_rows(rows) if any("first_revenue" in r for r in rows) else rows

    def check(found):
        return compare(shown, found, group)

    return verify_sql.build(request), check, None


def attach(result, runner=None):
    """Add ``sql_details.verify`` to ``result``; failures leave the answer untouched."""
    details = result.get("sql_details") or {}
    if details.get("verify"):
        return result
    try:
        if details.get("sql") and not details.get("parameters") and not details.get("queries") \
                and details.get("backend") == "postgres" and "ai_cross." in details["sql"]:
            statement = details["sql"]
            details["verify"] = {"postgres": statement, "snowflake": verify_sql.for_snowflake(statement)}
            result["sql_details"] = details
            return result
        built = build(result)
        if built is None:
            return result
        statement, check, note = built
        verify = {"postgres": statement, "snowflake": verify_sql.for_snowflake(statement), "note": note}
        try:
            if runner is None:
                from src.sales.structured import run_sql

                runner = run_sql
            from src.sales.queries import jsonable

            matched, total = check(jsonable(runner(statement)))
            verify.update(matched=matched, checked=total)
        except Exception as error:
            logging.getLogger(__name__).warning("Verification query failed: %s", type(error).__name__)
        details["verify"] = verify
        result["sql_details"] = details
    except Exception:
        logging.getLogger(__name__).exception("Could not build a verification query")
    return result
