from dataclasses import dataclass


@dataclass(frozen=True)
class Resource:
    """Immutable bookable resource record."""

    id: int
    name: str
    is_active: bool = True


@dataclass(frozen=True)
class Booking:
    """Immutable booking record."""

    id: int
    resource_id: int
    user_id: str
    start_ts: int
    end_ts: int
    status: str
    created_at: int
