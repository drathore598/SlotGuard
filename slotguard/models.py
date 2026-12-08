from dataclasses import dataclass


@dataclass(frozen=True)
class Resource:
    """Immutable bookable resource record."""

    id: int
    name: str
    is_active: bool = True
