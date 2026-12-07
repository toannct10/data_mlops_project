"""Self-contained SELECT statements built from a structured request.

Every value is written into the statement, so the text shown to the user is exactly
what ran and can be pasted into any SQL client. Only validated restaurant IDs, dates,
integers and fixed identifiers are ever interpolated. The same text runs on Snowflake
after the table names are swapped.
"""

import os
import re
from datetime import timedelta

from src.sales.periods import Period, month_end
from src.sales.request_parser import ORDER_METRICS

TABLES = {"orders": "ai_cross.orders", "reviews": "ai_cross.reviews"}
ASPECT_TABLE = "ai_cross.review_aspects"


def _status(value):
    return f"UPPER(order_status) = '{value}'"


def _count(condition):
    return f"SUM(CASE WHEN {condition} THEN 1 ELSE 0 END)"


def _money(condition):
    return f"SUM(CASE WHEN {condition} THEN COALESCE(total_amount, sales_amount) ELSE 0 END)"


def _sentiment(value):
    return _count(f"is_valid_sentiment AND UPPER(overall_sentiment) = '{value}'")


ELIGIBLE = _count("is_valid_sentiment")
EXPRESSIONS = {
    "total_orders": "COUNT(*)",
    "delivered_orders": _count(_status("DELIVERED")),
    "cancelled_orders": _count(_status("CANCELLED")),
    "refunded_orders": _count(_status("REFUNDED")),
    "pending_orders": _count(_status("PENDING")),
    "delivered_revenue": _money(_status("DELIVERED")),
    "cancelled_value": _money(_status("CANCELLED")),
    "refunded_value": _money(_status("REFUNDED")),
    "gross_value": "SUM(COALESCE(total_amount, sales_amount))",
    "average_order_value": f"{_money(_status('DELIVERED'))} * 1.0 / NULLIF({_count(_status('DELIVERED'))}, 0)",
    "cancellation_rate": f"{_count(_status('CANCELLED'))} * 1.0 / NULLIF(COUNT(*), 0)",
    "refund_rate": f"{_count(_status('REFUNDED'))} * 1.0 / NULLIF(COUNT(*), 0)",
    "review_count": "COUNT(*)",
    "eligible_reviews": ELIGIBLE,
    "positive_reviews": _sentiment("POSITIVE"),
    "negative_reviews": _sentiment("NEGATIVE"),
    "positive_rate": f"{_sentiment('POSITIVE')} * 1.0 / NULLIF({ELIGIBLE}, 0)",
    "negative_rate": f"{_sentiment('NEGATIVE')} * 1.0 / NULLIF({ELIGIBLE}, 0)",
    "average_rating_10": "AVG(CASE WHEN source = 'live_web' THEN rating * 2 ELSE rating END)",
}
# A ratio is only readable together with the counts it was computed from.
SUPPORT = {
    "average_order_value": ("delivered_revenue", "delivered_orders"),
    "cancellation_rate": ("cancelled_orders", "total_orders"),
    "refund_rate": ("refunded_orders", "total_orders"),
    "positive_rate": ("positive_reviews", "eligible_reviews"),
    "negative_rate": ("negative_reviews", "eligible_reviews"),
    "average_rating_10": ("review_count",),
}
RATIOS = set(SUPPORT)
# Ranking restaurants by a ratio needs enough records, or one order decides the winner.
MINIMUM = {"orders": 20, "reviews": 5}


def domain(metric):
    return "orders" if metric in ORDER_METRICS else "reviews"


def result_name(request, metric):
    """Column holding the answer for ``metric``."""
    return f"average_{metric}" if request.average else metric


def units_in(period, unit):
    """Calendar days, months or quarters touched by ``period``."""
    if unit == "day":
        return (period.end - period.start).days + 1
    months = 1 if unit == "month" else 3
    first, last = ((day.year * 12 + day.month - 1) // months for day in (period.start, period.end))
    return last - first + 1


def segments(request):
    """Periods cut along the listed time unit, so each row is divided by its own length."""
    size = {"month": 1, "restaurant_month": 1, "quarter": 3}.get(request.group)
    if not size:
        return list(request.periods)
    cut = []
    for period in request.periods:
        first = period.start
        while first <= period.end:
            last_month = (first.month - 1) // size * size + size
            last = min(month_end(first.year, last_month), period.end)
            cut.append(Period(first, last))
            first = last + timedelta(days=1)
    return cut


def unit_count(request, unit):
    """Number of ``unit`` in a result that covers all requested periods together."""
    return sum(units_in(p, unit) for p in request.periods)


def divisor(request, field):
    """SQL for the number each total is divided by."""
    parts = []
    separate = request.calculation == "compare" and len(request.periods) > 1
    for unit in request.average:
        if unit == "restaurant":
            parts.append("COUNT(DISTINCT restaurant_id)")
            continue
        pieces = segments(request)
        if separate or request.group in ("month", "quarter", "restaurant_month"):
            cases = " ".join(
                f"WHEN {field} BETWEEN DATE '{p.start}' AND DATE '{p.end}' THEN {units_in(p, unit)}" for p in pieces)
            parts.append(f"MAX(CASE {cases} END)")
        elif request.group == "day":
            parts.append("1")
        else:
            parts.append(str(unit_count(request, unit)))
    return " * ".join(parts)


def columns(metrics):
    wanted = []
    for metric in metrics:
        wanted += [metric, *SUPPORT.get(metric, ())]
    return list(dict.fromkeys(wanted))


def quoted(value):
    return "'" + str(value).replace("'", "''") + "'"


def restaurant_filter(ids):
    return "restaurant_id IN (" + ", ".join(map(quoted, ids)) + ")" if ids else None


def date_filter(field, periods):
    parts = [f"{field} BETWEEN DATE '{p.start}' AND DATE '{p.end}'" for p in periods]
    return parts[0] if len(parts) == 1 else "(" + " OR ".join(parts) + ")"


def floor_for(request):
    """Minimum record count applied when restaurants or days are ranked by a ratio."""
    if request.order == "none" or request.group not in ("restaurant", "day") or request.threshold:
        return None
    first = request.metrics[0]
    return (domain(first), MINIMUM[domain(first)]) if first in RATIOS else None


def _keys(request, field):
    keys = []
    if request.group in ("restaurant", "restaurant_month") or (request.calculation == "share" and request.group == "none"):
        keys.append(("restaurant_id", "restaurant_id"))
    if request.group == "restaurant_month":
        keys.append(("period", f"CAST(DATE_TRUNC('month', {field}) AS DATE)"))
    elif request.group in ("month", "quarter"):
        keys.append(("period", f"CAST(DATE_TRUNC('{request.group}', {field}) AS DATE)"))
    elif request.group == "day":
        keys.append(("period", field))
    if request.calculation == "compare" and len(request.periods) > 1:
        cases = " ".join(
            f"WHEN {field} BETWEEN DATE '{p.start}' AND DATE '{p.end}' THEN DATE '{p.start}'" for p in request.periods)
        keys.append(("period_start", f"CASE {cases} END"))
    return keys


def _block(request, name, metrics, ids):
    field = "order_date" if name == "orders" else "review_date"
    keys = _keys(request, field)
    select = []
    for alias, expression in keys:
        select.append(expression if alias == expression else f"{expression} AS {alias}")
        if alias == "restaurant_id":
            select.append("MAX(restaurant_name) AS restaurant_name")
    select += [f"{EXPRESSIONS[m]} AS {m}" for m in metrics]
    if request.average:
        by = divisor(request, field)
        select += [f"{EXPRESSIONS[m]} * 1.0 / NULLIF({by}, 0) AS {result_name(request, m)}" for m in metrics]
        select.append(f"{by} AS average_divisor")
    select.append(f"COUNT(*) AS {name[:-1]}_records")
    where = [date_filter(field, request.periods)]
    if restaurant_filter(ids):
        where.append(restaurant_filter(ids))
    text = "SELECT\n    " + ",\n    ".join(select) + f"\n  FROM {TABLES[name]}\n  WHERE " + "\n    AND ".join(where)
    if keys:
        text += "\n  GROUP BY " + ", ".join(expression for _, expression in keys)
    having = []
    if request.threshold and domain(request.threshold[0]) == name:
        having.append(f"COUNT(*) {request.threshold[1]} {int(request.threshold[2])}")
    floor = floor_for(request)
    if floor and floor[0] == name:
        base = ELIGIBLE if name == "reviews" else "COUNT(*)"
        having.append(f"{base} >= {floor[1]}")
    if having:
        text += "\n  HAVING " + " AND ".join(having)
    return text


def build(request):
    """Return the statement answering ``request``."""
    metrics = columns(request.metrics)
    first = result_name(request, request.metrics[0])
    names = list(dict.fromkeys([domain(request.metrics[0])] + [domain(m) for m in metrics]))
    if request.threshold and domain(request.threshold[0]) not in names:
        names.append(domain(request.threshold[0]))
    share = request.calculation == "share"
    # A share needs every restaurant for its total; the selection is applied afterwards.
    ids = [] if share else request.restaurant_ids
    blocks = [f"{n}_data AS (\n  {_block(request, n, [m for m in metrics if domain(m) == n], ids)}\n)" for n in names]
    keys = [alias for alias, _ in _keys(request, "x")]
    main = names[0] + "_data"
    select = []
    for alias in keys:
        select.append(f"{main}.{alias}")
        if alias == "restaurant_id":
            select.append(f"{main}.restaurant_name")
    for metric in metrics:
        source = domain(metric) + "_data"
        if source != main and metric not in RATIOS:
            select.append(f"COALESCE({source}.{metric}, 0) AS {metric}")
        else:
            select.append(f"{source}.{metric}")
        if request.average:
            average = result_name(request, metric)
            select.append(f"{source}.{average}" if source == main else f"COALESCE({source}.{average}, 0) AS {average}")
    if request.average:
        select.append(f"{main}.average_divisor")
    select.append(f"{main}.{names[0][:-1]}_records AS matched_records")
    source = main
    for other in names[1:]:
        required = request.threshold and domain(request.threshold[0]) == other
        on = " AND ".join(f"{main}.{k} = {other}_data.{k}" for k in keys) or "1 = 1"
        source += f"\n{'JOIN' if required else 'LEFT JOIN'} {other}_data ON {on}"
    combined = "SELECT\n  " + ",\n  ".join(select) + f"\nFROM {source}"
    direction = "ASC" if request.order == "lowest" else "DESC"

    if share:
        blocks.append(f"combined AS (\n{combined}\n)")
        blocks.append(f"totals AS (\n  SELECT SUM({first}) AS system_total FROM combined\n)")
        blocks.append(
            f"ranked AS (\n  SELECT combined.*, RANK() OVER (ORDER BY {first} {direction}) AS rank_position FROM combined\n)")
        chosen = restaurant_filter(request.restaurant_ids) if request.group == "none" else None
        condition = chosen or f"rank_position <= {int(request.limit or 100)}"
        label = ", ".join(f"ranked.{k}" + (", ranked.restaurant_name" if k == "restaurant_id" else "") for k in keys)
        return (
            "WITH " + ",\n".join(blocks)
            + f"\nSELECT {label}, ranked.{first}, totals.system_total,\n"
            f"  100.0 * ranked.{first} / NULLIF(totals.system_total, 0) AS share_percent,\n"
            f"  100.0 * SUM(ranked.{first}) OVER () / NULLIF(totals.system_total, 0) AS combined_share_percent,\n"
            "  ranked.rank_position\n"
            "FROM ranked\nJOIN totals ON 1 = 1\n"
            f"WHERE {condition}\nORDER BY ranked.rank_position, ranked.{keys[0]}\nLIMIT 100"
        )

    if request.calculation == "compare" and len(request.periods) > 1:
        partition = "".join(f"PARTITION BY {k} " for k in keys if k == "restaurant_id")
        previous = f"LAG({first}) OVER ({partition}ORDER BY period_start)"
        order = ", ".join([k for k in keys if k == "restaurant_id"] + ["period_start"])
        blocks.append(f"combined AS (\n{combined}\n)")
        return (
            "WITH " + ",\n".join(blocks)
            + f"\nSELECT combined.*,\n  {first} - {previous} AS change_value,\n"
            f"  100.0 * ({first} - {previous}) / NULLIF({previous}, 0) AS change_percent\n"
            f"FROM combined\nORDER BY {order}\nLIMIT 100"
        )

    if request.order != "none":
        blocks.append(f"combined AS (\n{combined}\n)")
        blocks.append(
            f"ranked AS (\n  SELECT combined.*, RANK() OVER (ORDER BY {first} {direction}) AS rank_position\n"
            f"  FROM combined\n  WHERE {first} IS NOT NULL\n)")
        return (
            "WITH " + ",\n".join(blocks)
            + f"\nSELECT *\nFROM ranked\nWHERE rank_position <= {int(request.limit or 1)}\n"
            f"ORDER BY rank_position, {keys[0]}\nLIMIT 20"
        )
    tail = "\nORDER BY " + ", ".join(f"{main}.{k}" for k in keys) + "\nLIMIT 100" if keys else ""
    return "WITH " + ",\n".join(blocks) + "\n" + combined + tail


def for_snowflake(statement):
    database = os.getenv("SNOWFLAKE_DATABASE") or "FOODY_PORTABLE"
    swaps = {
        TABLES["orders"]: f"{database}.STAGING.STG_ORDERS",
        # CROSS_REVIEWS holds the same review set as the PostgreSQL view.
        TABLES["reviews"]: f"{database}.STAGING.CROSS_REVIEWS",
        ASPECT_TABLE: f"{database}.STAGING.STG_REVIEW_ASPECTS",
    }
    for source, target in swaps.items():
        statement = re.sub(re.escape(source) + r"\b", target, statement)
    return statement
