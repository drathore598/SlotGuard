from slotguard.exceptions import BookingAlreadyCancelledError, ValidationError


def validate_window(start_ts: int, end_ts: int) -> None:
    """Validate a half-open non-negative UTC epoch interval."""
    if start_ts < 0 or end_ts <= start_ts:
        raise ValidationError("Invalid time window: require 0 <= start_ts < end_ts.")


def intervals_overlap(
    start_a: int,
    end_a: int,
    start_b: int,
    end_b: int,
) -> bool:
    """Return True iff two half-open intervals overlap."""
    validate_window(start_a, end_a)
    validate_window(start_b, end_b)
    return start_a < end_b and end_a > start_b


def ensure_cancellable(status: str) -> str:
    """Validate booking cancellation transition and return target status."""
    if status == "CONFIRMED":
        return "CANCELLED"
    if status == "CANCELLED":
        raise BookingAlreadyCancelledError("Booking is already cancelled.")
    raise ValidationError(f"Invalid booking status: {status!r}.")
