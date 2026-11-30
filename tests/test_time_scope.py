from datetime import date

import pytest

from src.sales.semantic_plan import next_month, parse_time_scope, plain

TODAY = date(2026, 11, 30)


def test_plain_removes_vietnamese_marks():
    assert plain("Đơn hàng Tháng Sáu") == "don hang thang sau"


def test_next_month_crosses_year():
    assert next_month("2025-12") == "2026-01"


@pytest.mark.parametrize(
    ("question", "periods"),
    [
        ("Doanh thu quý II/2026", ("2026-04", "2026-05", "2026-06")),
        ("Doanh thu từ tháng 5 sang tháng 6/2026", ("2026-05", "2026-06")),
    ],
)
def test_explicit_periods(question, periods):
    assert parse_time_scope(question, today=TODAY).periods == periods


def test_invalid_month_is_rejected():
    with pytest.raises(ValueError):
        parse_time_scope("Doanh thu tháng 13/2026", today=TODAY)
