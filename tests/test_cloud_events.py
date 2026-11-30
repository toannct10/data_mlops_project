import pytest

from src.cloud_incremental import collapse_events, validate_event
from src.portable import control


def order_event(sequence, status):
    return {
        "schema_version": 1,
        "event_id": f"event-{sequence}",
        "event_sequence": sequence,
        "event_type": "ORDER_CREATED" if sequence == 1 else "STATUS_CHANGED",
        "payload": {"order": {"order_id": "o1", "order_status": status}},
    }


@pytest.mark.parametrize("final", ["DELIVERED", "CANCELLED"])
def test_latest_order_state_wins_regardless_of_arrival_order(final):
    orders, reviews = collapse_events([order_event(3, final), order_event(1, "PENDING")])
    assert list(orders) == ["o1"]
    assert orders["o1"]["order"]["order_status"] == final
    assert not reviews


def test_duplicate_delivery_yields_one_order():
    orders, _ = collapse_events([order_event(1, "PENDING")] * 2)
    assert len(orders) == 1


def test_unknown_schema_is_rejected():
    with pytest.raises(ValueError):
        validate_event({**order_event(1, "PENDING"), "schema_version": 2})


def test_preflight_disabled_in_local_mode(monkeypatch):
    monkeypatch.setenv("FOODY_PORTABLE_MODE", "local")
    assert control.cloud_preflight()["status"] == "DISABLED"


@pytest.mark.parametrize("database", ["FOODY", "bad-name"])
def test_preflight_blocks_unsafe_targets(monkeypatch, database):
    monkeypatch.setenv("FOODY_PORTABLE_MODE", "cloud")
    monkeypatch.setenv("SNOWFLAKE_DATABASE", database)
    monkeypatch.setenv("FOODY_S3_PREFIX", "foody-portable")
    with pytest.raises(control.PortableConfigurationError):
        control.cloud_preflight()


def test_preflight_blocks_listed_account(monkeypatch):
    monkeypatch.setenv("FOODY_PORTABLE_MODE", "cloud")
    monkeypatch.setenv("SNOWFLAKE_DATABASE", "FOODY_PORTABLE")
    monkeypatch.setenv("FOODY_S3_PREFIX", "foody-portable")
    monkeypatch.setenv("SNOWFLAKE_ACCOUNT", "Example-Account")
    monkeypatch.setattr(control, "BLOCKED_ACCOUNT_SHA256", control._digest("example-account"))
    with pytest.raises(control.PortableConfigurationError, match="account is blocked"):
        control.cloud_preflight()
