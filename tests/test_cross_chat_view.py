import pytest
from streamlit.testing.v1 import AppTest


def render(result):
    def page(result):
        from src.ui.cross_chat_view import show_evidence

        show_evidence(result)

    return AppTest.from_function(page, args=(result,)).run()


@pytest.mark.parametrize(
    "result",
    [
        {"answer": "x"},
        {"analysis": {"plan": {}, "supporting_metrics": [], "review_evidence": []}},
        {"analysis": {"plan": {"start_date": "2026-11-01", "end_date": "2026-11-30"},
                      "supporting_metrics": [{"aspect": "SERVICE#GENERAL", "count": 2}],
                      "review_evidence": [{"review_id": "r1", "text": "Phục vụ chậm."}]}},
        {"analysis": {"supporting_metrics": [], "freshness": {}},
         "sql_details": {"sql": "SELECT 1", "generated": False}},
    ],
)
def test_answers_with_partial_details_do_not_break_the_page(result):
    assert not render(result).exception
