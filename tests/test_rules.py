import pytest

from slotguard.exceptions import BookingAlreadyCancelledError, ValidationError
from slotguard.rules import ensure_cancellable, intervals_overlap, validate_window


def test_validate_window_accepts_valid_interval() -> None:
    validate_window(1000, 2000)


@pytest.mark.parametrize(
    ("start_ts", "end_ts"),
    [
        (1000, 1000),
        (2000, 1000),
        (-1, 1000),
    ],
)
def test_validate_window_rejects_invalid_range(
    start_ts: int,
    end_ts: int,
) -> None:
    with pytest.raises(ValidationError):
        validate_window(start_ts, end_ts)


@pytest.mark.parametrize(
    ("start_a", "end_a", "start_b", "end_b", "expected"),
    [
        (100, 200, 100, 200, True),
        (100, 200, 150, 250, True),
        (150, 250, 100, 200, True),
        (100, 300, 150, 200, True),
        (150, 200, 100, 300, True),
        (100, 200, 200, 300, False),
        (200, 300, 100, 200, False),
        (100, 200, 300, 400, False),
    ],
)
def test_intervals_overlap_cases(
    start_a: int,
    end_a: int,
    start_b: int,
    end_b: int,
    expected: bool,
) -> None:
    assert intervals_overlap(start_a, end_a, start_b, end_b) is expected


def test_intervals_overlap_rejects_invalid_windows() -> None:
    with pytest.raises(ValidationError):
        intervals_overlap(200, 100, 150, 250)


def test_ensure_cancellable_transitions_confirmed_to_cancelled() -> None:
    assert ensure_cancellable("CONFIRMED") == "CANCELLED"


def test_ensure_cancellable_rejects_already_cancelled() -> None:
    with pytest.raises(BookingAlreadyCancelledError):
        ensure_cancellable("CANCELLED")


@pytest.mark.parametrize("status", ["", "PENDING", "confirmed"])
def test_ensure_cancellable_rejects_unknown_status(status: str) -> None:
    with pytest.raises(ValidationError):
        ensure_cancellable(status)
