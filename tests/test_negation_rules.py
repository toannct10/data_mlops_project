import pytest

from src.ordering.negation_rules import correct_aspects, refuses_to_return
from src.ordering.sentiment import overall_sentiment


@pytest.mark.parametrize("text", [
    "Nước dở, không bao giờ ghé lại lần hai",
    "Không bao giờ ghé lại lần hai",
    "Sẽ không quay lại nữa",
    "Không đến nữa đâu",
    "Chẳng bao giờ mua lại",
    "Không có lần sau",
])
def test_refusal_to_return_is_detected(text):
    assert refuses_to_return(text)


@pytest.mark.parametrize("text", [
    "Trà ngon, sẽ ghé lại",
    "Không thể không quay lại",
    "Không đến nỗi tệ, sẽ quay lại",
    "Quán đẹp, không bao giờ chán",
    "",
])
def test_praise_is_not_flagged(text):
    assert not refuses_to_return(text)


def test_reported_review_becomes_negative():
    text = "Nước dở, không bao giờ ghé lại lần hai"
    model_output = [{"label": "RESTAURANT#GENERAL", "sentiment": "positive", "score": 0.7}]
    aspects, changed = correct_aspects(text, model_output)
    assert changed
    assert overall_sentiment(aspects)[0] == "NEGATIVE"
    assert model_output[0]["sentiment"] == "positive"  # input is not modified


def test_missing_general_aspect_is_added_for_refusal():
    aspects, changed = correct_aspects("Không bao giờ quay lại", [])
    assert changed and aspects[0]["label"] == "RESTAURANT#GENERAL"
    assert overall_sentiment(aspects)[0] == "NEGATIVE"


def test_food_criticism_flips_non_negative_food_aspect():
    aspects, changed = correct_aspects("Nước dở", [{"label": "FOOD#QUALITY", "sentiment": "neutral", "score": 0.48}])
    assert changed and aspects[0]["sentiment"] == "negative"


def test_negated_criticism_is_left_alone():
    aspects, changed = correct_aspects("Nước không dở", [{"label": "FOOD#QUALITY", "sentiment": "positive", "score": 0.6}])
    assert not changed and aspects[0]["sentiment"] == "positive"


def test_short_drink_complaint_becomes_negative():
    given = [
        {"label": "DRINKS#QUALITY", "sentiment": "positive", "score": 0.45},
        {"label": "DRINKS#STYLE&OPTIONS", "sentiment": "positive", "score": 0.5},
    ]
    aspects, changed = correct_aspects("thức uống dở", given)
    assert changed and overall_sentiment(aspects)[0] == "NEGATIVE"


def test_price_complaint_with_noisy_positive_is_negative():
    given = [
        {"label": "DRINKS#PRICES", "sentiment": "negative", "score": 0.32},
        {"label": "DRINKS#QUALITY", "sentiment": "negative", "score": 0.32},
        {"label": "DRINKS#STYLE&OPTIONS", "sentiment": "positive", "score": 0.32},
        {"label": "RESTAURANT#GENERAL", "sentiment": "negative", "score": 0.37},
    ]
    assert overall_sentiment(given)[0] == "NEUTRAL"  # what the model alone gives
    aspects, changed = correct_aspects("Nước uống quá dở không xứng đáng với số tiền bỏ ra", given)
    assert changed and overall_sentiment(aspects)[0] == "NEGATIVE"


def test_complaint_without_quality_aspect_adds_drink_aspect():
    aspects, _ = correct_aspects("trà dở", [])
    assert [a["label"] for a in aspects] == ["DRINKS#QUALITY"]


def test_unrelated_words_with_do_are_not_complaints():
    given = [{"label": "SERVICE#GENERAL", "sentiment": "positive", "score": 0.9}]
    for text in ("Do hôm nay đông nên phục vụ hơi chậm", "Quán ở đó rất đẹp", "Đồ uống dở dang"):
        aspects, changed = correct_aspects(text, given)
        assert not changed and aspects == given


def test_not_to_my_taste_is_negative_even_when_model_finds_nothing():
    aspects, changed = correct_aspects("dồ uống không hợp khẩu vị với tôi", [])
    assert changed and [a["label"] for a in aspects] == ["DRINKS#QUALITY"]
    assert overall_sentiment(aspects)[0] == "NEGATIVE"


def test_not_to_my_taste_overrides_weak_positive():
    given = [
        {"label": "DRINKS#QUALITY", "sentiment": "positive", "score": 0.38},
        {"label": "DRINKS#STYLE&OPTIONS", "sentiment": "positive", "score": 0.35},
    ]
    aspects, _ = correct_aspects("đồ uống không hợp khẩu vị với tôi", given)
    assert overall_sentiment(aspects)[0] == "NEGATIVE"


def test_taste_praise_and_double_negative_are_not_flagged():
    given = [{"label": "DRINKS#QUALITY", "sentiment": "positive", "score": 0.8}]
    for text in ("Đồ uống hợp khẩu vị, không chỉ ngon mà còn rẻ", "Không thể không ngon"):
        aspects, changed = correct_aspects(text, given)
        assert not changed and aspects == given


def test_neutral_review_stays_neutral():
    given = [{"label": "FOOD#QUALITY", "sentiment": "neutral", "score": 0.46}]
    aspects, changed = correct_aspects("Món bình thường, phục vụ cũng bình thường", given)
    assert not changed and overall_sentiment(aspects)[0] == "NEUTRAL"


def test_strong_praise_survives_a_complaint():
    given = [{"label": "SERVICE#GENERAL", "sentiment": "positive", "score": 0.92},
             {"label": "DRINKS#QUALITY", "sentiment": "neutral", "score": 0.4}]
    aspects, _ = correct_aspects("Nước dở nhưng nhân viên rất nhiệt tình", given)
    assert {a["label"]: a["sentiment"] for a in aspects} == {
        "SERVICE#GENERAL": "positive", "DRINKS#QUALITY": "negative"}


def test_praise_keeps_model_output():
    given = [{"label": "RESTAURANT#GENERAL", "sentiment": "positive", "score": 0.91}]
    aspects, changed = correct_aspects("Trà ngon, sẽ ghé lại", given)
    assert not changed and aspects == given
