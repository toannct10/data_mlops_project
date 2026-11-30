import pytest

from src.security.analytical_sql import parse_select
from src.security.public_ordering import WindowLimit, require_invitation


def test_single_select_is_accepted():
    assert parse_select("SELECT restaurant_id FROM ai_cross.orders;") is not None


@pytest.mark.parametrize(
    "statement",
    [
        "DELETE FROM fact_order",
        "UPDATE fact_order SET total_amount=0",
        "DROP TABLE fact_order",
        "SELECT 1; SELECT 2",
        "SELECT 1 -- comment",
        "SELECT 1 UNION SELECT 2",
    ],
)
def test_unsafe_sql_is_rejected(statement):
    with pytest.raises(ValueError):
        parse_select(statement)


def test_window_limit_blocks_after_quota():
    limit = WindowLimit(2)
    assert [limit.allow() for _ in range(3)] == [True, True, False]


def test_invitation_fails_closed(monkeypatch):
    from fastapi import HTTPException

    monkeypatch.delenv("FOODY_PUBLIC_ORDERING_CODE", raising=False)
    with pytest.raises(HTTPException) as error:
        require_invitation("anything", "key")
    assert error.value.status_code == 503
