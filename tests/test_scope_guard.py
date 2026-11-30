import json
import re
from pathlib import Path

import pytest

from src.sales.scope_guard import REFUSAL, in_scope

ROOT = Path(__file__).resolve().parents[1]
CATALOG = [
    {"restaurant_id": "145", "restaurant_name": "Starbucks Coffee - Nguyễn Văn Trỗi", "is_live_demo": True},
    {"restaurant_id": "2642", "restaurant_name": "Gà Rán Chicken Plus - Tô Ký", "is_live_demo": True},
    {"restaurant_id": "1803", "restaurant_name": "AZ Tea - Trà Trái Cây - Đặng Văn Ngữ", "is_live_demo": True},
]
TALK = {"restaurant_scope": ["145"], "period_scope": ["2026-06-01", "2026-06-30"]}


def evaluation_conversations():
    text = (ROOT / "ALL_50_AI_QUESTIONS.md").read_text("utf-8-sig")
    for line in re.findall(r"^- \*\*C\d\d — [A-Z]+\*\*: (.+?)\s*$", text, re.M):
        yield [turn.strip() for turn in line.split("→")]
    for case in json.loads((ROOT / "scripts/ai_eval/paraphrases.json").read_text("utf-8")):
        if case["id"].startswith("C"):
            yield case["turns"]


def test_no_evaluation_question_is_refused():
    conversations = list(evaluation_conversations())
    assert len(conversations) == 33
    refused = []
    for turns in conversations:
        for number, question in enumerate(turns):
            try:
                if not in_scope(question, CATALOG, TALK if number else None):
                    refused.append(question)
            except ValueError:
                pass  # An unknown restaurant ID keeps its own explanation.
    assert refused == []


@pytest.mark.parametrize(
    "question",
    [
        "hôm nay tôi muốn đi chơi đâu",
        "Thời tiết hôm nay thế nào?",
        "Bạn khỏe không?",
        "Tổng thống Mỹ là ai?",
        "Viết cho tôi một bài thơ về mùa thu",
        "1 + 1 bằng mấy",
        "Giá vàng hôm nay bao nhiêu?",
        "Gợi ý địa điểm du lịch liên quan đến biển",
        "Đặt khách sạn ở Đà Lạt",
        "asdfgh",
    ],
)
def test_unrelated_questions_are_refused(question):
    assert not in_scope(question, CATALOG)
    assert not in_scope(question, CATALOG, TALK)


@pytest.mark.parametrize(
    "question",
    [
        "doanh thu tháng này bao nhiêu",
        "tháng có review tích cực nhiều nhất có doanh thu là bao nhiêu",
        "Khách hàng thường phàn nàn về vấn đề gì nhất?",
        "Quán có bị chê đắt không?",
        "Starbucks dạo này thế nào?",
        "Đơn mới nhất là đơn nào?",
        "Món gà ở đây có ngon không, khách nói gì?",
    ],
)
def test_restaurant_questions_are_accepted(question):
    assert in_scope(question, CATALOG)


def test_short_follow_up_needs_a_conversation():
    assert not in_scope("Còn tháng 5 thì sao?", CATALOG)
    assert in_scope("Còn tháng 5 thì sao?", CATALOG, TALK)


def test_refusal_wording():
    assert REFUSAL == "Xin lỗi chúng tôi không thể trả lời câu hỏi này."
