import pytest
import requests

from src.llm import gateway as llm
from src.sales.compound import present


class Slots:
    def __init__(self, busy):
        self.busy = busy

    def get(self, url, timeout):
        assert url.endswith("/slots")
        body = [{"is_processing": self.busy}]
        return type("R", (), {"status_code": 200, "json": lambda self: body})()


def model(busy):
    instance = llm.LLMGateway.__new__(llm.LLMGateway)
    instance.url, instance.session = "http://qwen:8193", Slots(busy)
    instance._generate = lambda **kwargs: "generated"
    return instance


def test_idle_model_is_used():
    assert model(False).generate(system="s", user="u") == "generated"
    assert not llm._GENERATING.locked()


def test_busy_model_fails_at_once_so_callers_use_their_fallback():
    with pytest.raises(llm.ModelBusy):
        model(True).generate(system="s", user="u")
    assert not llm._GENERATING.locked()
    # Callers catch one of these two; both must cover a busy model.
    assert issubclass(llm.ModelBusy, requests.RequestException) and issubclass(llm.ModelBusy, ValueError)


def test_second_request_in_the_same_process_does_not_queue():
    first = model(False)

    def while_generating(**kwargs):
        with pytest.raises(llm.ModelBusy):
            model(False).generate(system="s", user="u")
        return "done"

    first._generate = while_generating
    assert first.generate(system="s", user="u") == "done"
    assert not llm._GENERATING.locked()


def test_conclusion_comes_first_and_unasked_figures_are_left_out():
    result = {
        "operation": "worst_month_revenue",
        "explanation": "Có 2 tháng cùng đứng đầu.",
        "rows": [{"period": "2025-01-01", "negative_reviews": 4, "delivered_revenue": 100,
                  "total_orders": 9, "rating_10": 7.4}],
    }
    text = present(result, "2025")
    assert text.startswith("Có 2 tháng cùng đứng đầu.")
    assert "số đánh giá tiêu cực là 4" in text and "100 đồng" in text
    assert "tổng số đơn hàng" not in text and "điểm đánh giá" not in text
