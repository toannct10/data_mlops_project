from datetime import date

import pytest

from src.sales import complaints
from src.sales.compound import kind
from src.sales.cross_router import route_cross
from src.sales.order_questions import classify, period

CATALOG = [{"restaurant_id": "145", "restaurant_name": "Quán A - Phố B", "is_live_demo": True}]


@pytest.mark.parametrize(
    "question",
    [
        "Tháng nào có doanh thu cao nhất?",
        "Doanh thu của nhà hàng 145 trong tháng 6/2026 có cao hơn tháng 5 không?",
        "Nhà hàng nào có nhiều đơn hàng nhưng giá trị trung bình mỗi đơn thấp?",
        "Doanh thu của 3 nhà hàng hàng đầu chiếm bao nhiêu phần trăm tổng doanh thu?",
        "Tháng nào có tỷ lệ đơn hàng bị hủy cao nhất, nhưng vẫn có ít nhất 100 đơn?",
        "Nếu loại bỏ các đơn bị hủy, doanh thu của tháng 6/2026 thay đổi như thế nào?",
    ],
)
def test_aggregate_questions_are_not_answered_with_one_number(question):
    assert classify(question) is None


@pytest.mark.parametrize(
    ("question", "metric"),
    [
        ("Có tổng cộng bao nhiêu đơn hàng?", "order_count"),
        ("Có bao nhiêu đơn hàng đã giao thành công?", "delivered_orders"),
        ("Doanh thu tháng 6/2026 là bao nhiêu?", "delivered_revenue"),
        ("Đơn hàng mới nhất là đơn nào?", "latest_order"),
    ],
)
def test_single_lookups_pick_the_right_metric(question, metric):
    assert classify(question) == metric


def test_invalid_month_is_explained_in_vietnamese():
    with pytest.raises(ValueError, match="Tháng không hợp lệ"):
        period("Doanh thu tháng 13/2026", date(2026, 11, 30))


@pytest.mark.parametrize(
    ("question", "forbidden"),
    [
        ("Chương trình khuyến mãi ảnh hưởng đánh giá thế nào?", "cancellation_rate"),
        ("Thời điểm này doanh thu ra sao?", "average_rating_10"),
    ],
)
def test_words_containing_keywords_do_not_change_the_metric(question, forbidden):
    plan = route_cross(question, CATALOG, selected_id="145", today=date(2026, 11, 30))
    assert plan.metric != forbidden


def test_follow_up_about_reviews_keeps_the_scope_without_legacy_route():
    state = {"restaurant_scope": ["145"], "period_scope": ["2026-06-01", "2026-06-30"]}
    plan = route_cross(
        "Vậy review tiêu cực của nhà hàng đó trong cùng tháng thì sao?",
        CATALOG, selected_id="145", state=state, today=date(2026, 11, 30),
    )
    assert plan.route == "review_sql" and plan.metric == "negative_review_count"
    assert plan.restaurant_ids == ["145"] and plan.start_date == "2026-06-01"


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("Khách hàng thường phàn nàn về vấn đề gì nhất?", "complaint"),
        ("Review tiêu cực của quán chủ yếu nói về điều gì?", "complaint"),
        ("Review của quán có thường phàn nàn về giá cả không?", "price"),
        ("Bạn đề xuất cải thiện điều gì?", "recommend"),
        ("Nhà hàng nào có nhiều review tiêu cực nhất?", None),
        ("Quán có bao nhiêu review tiêu cực?", None),
        ("Khách chê món ăn hay phục vụ nhiều hơn?", None),
    ],
)
def test_complaint_intent(question, expected):
    assert complaints.intent(question) == expected


def test_causal_questions_cover_service_as_well_as_food():
    question = "Có phải dịch vụ kém khiến doanh thu giảm trong tháng 6/2026 không?"
    assert kind(question, "cross") == "causal_food"
    assert complaints.focus_aspects(question) == ["SERVICE#GENERAL"]


@pytest.mark.parametrize(
    ("text", "excluded"),
    [
        ("Đơn bị hủy trước khi mình nhận món.", True),
        ("Đơn bị hủy, mà lần trước đồ ăn cũng nguội.", False),
        ("Món gà hơi mặn.", False),
    ],
)
def test_cancellation_only_reviews_are_not_food_evidence(text, excluded):
    assert complaints.cancellation_only(text) is excluded


def test_generation_grammar_has_no_length_bounds():
    from src.sales.cross_sql import SQL_GRAMMAR
    from src.sales.text_to_sql import SQLDraft, grammar_schema

    for schema in (SQL_GRAMMAR, grammar_schema(SQLDraft.model_json_schema())):
        assert "maxLength" not in str(schema) and "minLength" not in str(schema)
    assert SQLDraft.model_json_schema()["properties"]["sql"]["maxLength"] == 6000


def test_cancellation_labels_do_not_decide_the_top_complaint(monkeypatch):
    rows = [{"aspect": "FOOD#QUALITY", "review_id": f"f{i}", "review_text": "Đơn bị hủy trước khi mình nhận món."}
            for i in range(3)]
    rows += [{"aspect": "SERVICE#GENERAL", "review_id": f"s{i}", "review_text": "Phục vụ chậm."} for i in range(2)]
    monkeypatch.setattr(complaints, "_rows", lambda *a: rows)
    ranked, labelled, removed = complaints.adjusted_counts(None, ["145"], "2026-01-01", "2026-06-30")
    assert [r["aspect"] for r in ranked] == ["SERVICE#GENERAL"]
    assert labelled["FOOD#QUALITY"] == 3 and removed == 3


def test_negative_reviews_without_usable_aspects_are_still_reported(monkeypatch):
    review = {"review_id": "r1", "restaurant_id": "2642", "restaurant_name": "Quán",
              "review_date": "2026-06-27", "review_text": "Đơn bị hủy trước khi mình nhận món."}

    def rows(conn, sql, params):
        if "COUNT(*) AS negative" in sql:
            return [{"negative": 3, "eligible": 95}]
        if "a.aspect" in sql:
            return [{"aspect": "FOOD#QUALITY", **review}]
        return [{**review, "review_id": f"r{i}"} for i in range(3)]

    monkeypatch.setattr(complaints, "_rows", rows)
    answer, evidence, _ = complaints.answer(
        None, "Review tiêu cực chủ yếu nói về điều gì?", ids=["2642"],
        start="2026-06-01", end="2026-06-30", name="Quán")
    assert "3 đánh giá tiêu cực" in answer and "đơn bị hủy" in answer and len(evidence) == 1
