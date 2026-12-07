"""Question reading, exact dates and checking SQL; needs neither a database nor a model."""

from datetime import date

import pytest
import sqlglot

from src.sales import structured, verify_sql
from src.sales.periods import Period, parse_periods
from src.sales.request_parser import parse
from src.sales.semantic_plan import plain
from src.sales.understanding import Reading
from src.security.analytical_sql import parse_select

TODAY = date(2026, 12, 4)  # A Friday.
CATALOG = [
    {"restaurant_id": "145", "restaurant_name": "AZ Tea - Phố A", "is_live_demo": True},
    {"restaurant_id": "2642", "restaurant_name": "Chicken Plus - Phố B", "is_live_demo": True},
]
SCOPE = {"selected_id": "145", "start": "2025-01-01", "end": "2026-12-04", "today": TODAY}


def read(question, **changes):
    return parse(question, CATALOG, **{**SCOPE, **changes})


def days(question):
    return [(str(p.start), str(p.end)) for p in parse_periods(plain(question), today=TODAY).periods]


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("hôm nay", [("2026-12-04", "2026-12-04")]),
        ("hôm qua", [("2026-12-03", "2026-12-03")]),
        ("tuần này", [("2026-11-30", "2026-12-04")]),
        ("tuần trước", [("2026-11-23", "2026-11-29")]),
        ("7 ngày qua", [("2026-11-28", "2026-12-04")]),
        ("3 tháng gần đây", [("2026-09-01", "2026-11-30")]),
        ("tháng này", [("2026-12-01", "2026-12-04")]),
        ("tháng trước", [("2026-11-01", "2026-11-30")]),
        ("quý 2/2026", [("2026-04-01", "2026-06-30")]),
        ("quý 2 2026", [("2026-04-01", "2026-06-30")]),
        ("quý trước", [("2026-07-01", "2026-09-30")]),
        ("6 tháng đầu năm 2026", [("2026-01-01", "2026-06-30")]),
        ("tháng 2 2026", [("2026-02-01", "2026-02-28")]),
        ("từ tháng 3 đến tháng 6 năm 2026", [("2026-03-01", "2026-06-30")]),
        ("từ ngày 1/5/2026 đến 15/5/2026", [("2026-05-01", "2026-05-15")]),
        ("từ 1 đến 7/11", [("2026-11-01", "2026-11-07")]),
        ("ngày 3/12/2026", [("2026-12-03", "2026-12-03")]),
        ("tháng 4 và tháng 5/2026", [("2026-04-01", "2026-04-30"), ("2026-05-01", "2026-05-31")]),
        ("tháng 12/2025 và tháng 1/2026", [("2025-12-01", "2025-12-31"), ("2026-01-01", "2026-01-31")]),
        ("năm ngoái", [("2025-01-01", "2025-12-31")]),
        ("từ đầu năm đến nay", [("2026-01-01", "2026-12-04")]),
    ],
)
def test_time_expressions_become_exact_dates(question, expected):
    assert days("Doanh thu " + question) == expected


@pytest.mark.parametrize("question", ["tháng 13/2026", "tháng 0/2026", "ngày 30/2/2026"])
def test_impossible_dates_are_explained(question):
    with pytest.raises(ValueError, match="không hợp lệ"):
        days(question)


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("Doanh thu tháng này so với tháng trước", [("2026-11-01", "2026-11-30"), ("2026-12-01", "2026-12-04")]),
        ("Doanh thu tháng 5/2026 so với cùng kỳ năm ngoái", [("2025-05-01", "2025-05-31"), ("2026-05-01", "2026-05-31")]),
        ("So với tháng 4/2026, doanh thu tháng 5/2026 tăng hay giảm?", [("2026-04-01", "2026-04-30"), ("2026-05-01", "2026-05-31")]),
    ],
)
def test_comparisons_use_both_periods_in_order(question, expected):
    request = read(question).request
    assert request.calculation == "compare"
    assert [(str(p.start), str(p.end)) for p in request.periods] == expected


@pytest.mark.parametrize(
    ("question", "metrics", "ids", "group", "order", "limit"),
    [
        ("Nhà hàng 2642 bị hủy bao nhiêu đơn trong tháng 5/2026?", ["cancelled_orders"], ["2642"], "none", "none", None),
        ("Cả hệ thống đã thu về bao nhiêu tiền từ các đơn giao thành công?", ["delivered_revenue"], [], "none", "none", None),
        ("Quán này có bao nhiêu đơn giao thành công?", ["delivered_orders"], ["145"], "none", "none", None),
        ("Top 5 nhà hàng có doanh thu cao nhất quý 2/2026", ["delivered_revenue"], [], "restaurant", "highest", 5),
        ("Quán nào có nhiều đơn bị hủy nhất tháng trước?", ["cancelled_orders"], [], "restaurant", "highest", None),
        ("Tỷ lệ hủy đơn theo tháng năm 2026 của AZ Tea", ["cancellation_rate"], ["145"], "month", "none", None),
        ("Đơn hủy làm mất bao nhiêu tiền trong tháng 6/2026?", ["cancelled_value"], ["145"], "none", "none", None),
        ("Tháng nào có nhiều đánh giá tích cực nhất và doanh thu bao nhiêu?",
         ["positive_reviews", "delivered_revenue"], ["145"], "month", "highest", None),
        ("Giá trị trung bình mỗi đơn của Chicken Plus quý 1 năm 2026", ["average_order_value"], ["2642"], "none", "none", None),
        ("Ngày nào trong tháng 11/2026 có doanh thu thấp nhất?", ["delivered_revenue"], ["145"], "day", "lowest", None),
    ],
)
def test_understood_questions_need_no_model(question, metrics, ids, group, order, limit):
    parsed = read(question)
    request = parsed.request
    assert parsed.confident, parsed.unknown
    assert (request.metrics, request.restaurant_ids, request.group, request.order, request.limit) == (
        metrics, ids, group, order, limit)


def test_share_and_threshold_are_read():
    share = read("Ba quán doanh thu lớn nhất đóng góp mấy phần trăm toàn hệ thống?")
    assert share.confident
    assert (share.request.calculation, share.request.limit, share.request.restaurant_ids) == ("share", 3, [])
    limited = read("Trong các tháng có từ 100 đơn trở lên, tháng nào quán này có tỷ lệ hủy cao nhất?")
    assert limited.confident
    assert limited.request.threshold == ("total_orders", ">=", 100)


@pytest.mark.parametrize(
    "question",
    [
        "Quán nào bị khách quay lưng nhiều nhất?",
        "Doanh thu ngoài các đơn bị hủy trên 100 nghìn",
        "Doanh thu cuối tuần tháng 5/2026",
        "Lợi nhuận tháng 5 là bao nhiêu?",
    ],
)
def test_unexplained_wording_is_never_answered_by_rules(question):
    assert not read(question).confident


def test_unknown_restaurant_is_named():
    with pytest.raises(ValueError, match="9999"):
        read("Doanh thu quán 9999")


def test_follow_up_changes_only_what_it_states():
    first = structured.fast("Doanh thu tháng 5/2026 của Chicken Plus", CATALOG, runner=lambda sql: [], **SCOPE)
    state = first["conversation_state"]
    second = read("Còn tháng 6 thì sao?", state=state)
    assert second.confident
    assert (second.request.metrics, second.request.restaurant_ids) == (["delivered_revenue"], ["2642"])
    assert second.request.periods == [Period(date(2026, 6, 1), date(2026, 6, 30))]


@pytest.mark.parametrize(
    "question",
    [
        "Doanh thu tháng 5/2026",
        "Top 3 nhà hàng có doanh thu cao nhất quý 2/2026",
        "So sánh số đơn bị hủy tháng 4/2026 và tháng 5/2026",
        "Tháng nào năm 2026 có nhiều đánh giá tiêu cực nhất?",
        "Ba quán doanh thu lớn nhất đóng góp mấy phần trăm toàn hệ thống?",
        "Quán nào có tỷ lệ hủy cao nhất và doanh thu bao nhiêu?",
        "Doanh thu và đánh giá tích cực theo nhà hàng quý 1/2026",
    ],
)
@pytest.mark.parametrize("dialect", ["postgres", "snowflake"])
def test_statements_are_single_selects_in_both_dialects(question, dialect):
    statement = verify_sql.build(read(question).request)
    if dialect == "snowflake":
        statement = verify_sql.for_snowflake(statement)
        assert "ai_cross" not in statement
    assert "%s" not in statement
    parse_select(statement, dialect)


def test_suggested_wordings_are_understood():
    for question in ("Doanh thu ngoài các đơn bị hủy trên 100 nghìn", "Quán nào bị khách quay lưng, ít đơn nhất tháng 5?"):
        request = read(question).request
        if request.metrics:
            suggestion = structured.canonical_question(request)
            assert read(suggestion).confident, suggestion
    for example in structured.EXAMPLES:
        assert read(example).confident, example


def reading(**values):
    base = {"metrics": [], "group_by": "none", "order": "none", "calculation": "value", "supported": True}
    return Reading(**{**base, **values})


def test_model_cannot_invent_grouping_or_ranking():
    question = "Tháng 5/2026 Chicken Plus được khách ghé mua mấy lần?"
    request = structured.merge(
        read(question), reading(metrics=["total_orders"], group_by="month", order="highest"), question)
    assert (request.group, request.order, request.restaurant_ids) == ("none", "none", ["2642"])


def test_model_cannot_replace_a_figure_the_question_names():
    question = "Doanh thu và lượng khách quay lưng tháng 5/2026"
    request = structured.merge(read(question), reading(metrics=["cancelled_orders"]), question)
    assert request.metrics[0] == "delivered_revenue"


class Gateway:
    def __init__(self, value=None, error=None):
        self.value, self.error = value, error

    def __call__(self):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def generate(self, **kwargs):
        if self.error:
            raise self.error
        return self.value, {}


def interpret(question, gateway):
    def runner(_sql):
        return [{"restaurant_id": "2642", "restaurant_name": "Chicken Plus", "cancelled_orders": 4,
                 "matched_records": 9, "rank_position": 1}]

    return structured.interpret(question, CATALOG, runner=runner, gateway_factory=gateway, **SCOPE)


def test_model_reading_is_stated_in_the_answer():
    value = {"metrics": ["cancelled_orders"], "group_by": "restaurant", "order": "highest",
             "calculation": "value", "supported": True}
    result = interpret("Quán nào bị khách quay lưng nhiều nhất?", Gateway(value))
    assert result["answer_mode"] == "QWEN_UNDERSTOOD"
    assert "Tôi hiểu bạn hỏi: số đơn bị hủy" in result["answer"]
    assert result["sql_details"]["sql"] == result["sql_details"]["verify"]["postgres"]


@pytest.mark.parametrize("gateway", [Gateway(error=ValueError("model_busy")), Gateway({"nonsense": 1})])
def test_without_a_reliable_reading_no_figure_is_given(gateway):
    result = interpret("Quán nào bị khách quay lưng nhiều nhất?", gateway)
    assert result["answer_mode"] == "CLARIFICATION"
    assert not result["analysis"]["supporting_metrics"]


def test_that_restaurant_means_the_winner_but_a_new_period_ranks_again():
    def runner(_sql):
        return [{"restaurant_id": "2642", "restaurant_name": "Chicken Plus", "cancelled_orders": 4,
                 "matched_records": 9, "rank_position": 1}]

    first = structured.fast("Quán nào có nhiều đơn bị hủy nhất tháng 5/2026?", CATALOG, runner=runner, **SCOPE)
    state = first["conversation_state"]
    winner = read("Quán đó có doanh thu bao nhiêu?", state=state).request
    assert winner.restaurant_ids == ["2642"]
    again = read("Còn tháng 6/2026?", state=state).request
    assert (again.restaurant_ids, again.group, again.order, again.metrics) == (
        [], "restaurant", "highest", ["cancelled_orders"])


@pytest.mark.parametrize(
    "question, metric, group, units",
    [
        ("doanh thu trunh bình mỗi tháng năm 2026", "delivered_revenue", "none", ("month",)),
        ("doanh thu trung bình năm 2026", "delivered_revenue", "none", ("month",)),
        ("doanh thu trung bình tháng 5/2026", "delivered_revenue", "none", ("day",)),
        ("số đơn hàng trung bình mỗi ngày trong quý 2/2026", "total_orders", "none", ("day",)),
        ("doanh thu trung bình mỗi nhà hàng quý 2/2026", "delivered_revenue", "none", ("restaurant",)),
        ("doanh thu bình quân mỗi tháng của từng nhà hàng năm 2026", "delivered_revenue", "restaurant", ("month",)),
        ("doanh thu trung bình mỗi ngày theo từng tháng năm 2026", "delivered_revenue", "month", ("day",)),
        ("doanh thu trung bình mỗi đơn tháng 5/2026", "average_order_value", "none", ()),
        ("giá trị đơn trung bình mỗi tháng năm 2026", "average_order_value", "month", ()),
        ("điểm đánh giá trung bình mỗi tháng năm 2026", "average_rating_10", "month", ()),
    ],
)
def test_averages(question, metric, group, units):
    parsed = parse(question, CATALOG, today=date(2026, 12, 5))
    assert parsed.confident, parsed.unknown
    request = parsed.request
    assert (request.metrics, request.group, request.average) == ([metric], group, units)


@pytest.mark.parametrize(
    "question, divisor",
    [
        ("doanh thu trung bình mỗi tháng năm 2026", "NULLIF(12, 0)"),
        ("doanh thu trung bình tháng 2/2026", "NULLIF(28, 0)"),
        ("doanh thu trung bình mỗi quý năm 2025", "NULLIF(4, 0)"),
        ("doanh thu trung bình mỗi ngày theo từng tháng năm 2026", "THEN 31"),
        ("so sánh doanh thu trung bình mỗi ngày tháng 4/2026 và tháng 5/2026", "THEN 30"),
        ("doanh thu trung bình mỗi nhà hàng quý 2/2026", "COUNT(DISTINCT restaurant_id)"),
    ],
)
def test_average_sql(question, divisor):
    statement = verify_sql.build(parse(question, CATALOG, today=date(2026, 12, 5)).request)
    assert divisor in statement and "average_delivered_revenue" in statement
    for dialect, text in (("postgres", statement), ("snowflake", verify_sql.for_snowflake(statement))):
        assert sqlglot.parse_one(text, read=dialect) is not None


def test_average_answer_and_follow_up():
    row = {"delivered_revenue": 1200, "average_delivered_revenue": 100.0, "average_divisor": 12, "matched_records": 5}
    result = structured.fast("doanh thu trung bình mỗi tháng năm 2026", CATALOG, runner=lambda _: [row], **SCOPE)
    assert "trung bình mỗi tháng: 100 đồng (tổng 1.200 đồng, chia cho 12)" in result["answer"]
    follow = read("còn năm 2025?", state=result["conversation_state"]).request
    assert (follow.metrics, follow.average) == (["delivered_revenue"], ("month",))


def test_month_listing_names_months_without_records():
    rows = [{"period": f"2026-{m:02d}-01", "delivered_revenue": 1, "matched_records": 1} for m in range(1, 13) if m != 7]
    result = structured.fast("doanh thu theo từng tháng năm 2026", CATALOG, runner=lambda _: rows, **SCOPE)
    assert "Không có bản ghi nào trong tháng 7/2026 " in result["answer"]


def test_snowflake_statement_uses_the_matching_warehouse_objects():
    text = verify_sql.for_snowflake("SELECT 1 FROM ai_cross.reviews r JOIN ai_cross.review_aspects a ON 1 = 1")
    assert "STAGING.CROSS_REVIEWS r" in text and "STAGING.STG_REVIEW_ASPECTS a" in text and "ai_cross" not in text
