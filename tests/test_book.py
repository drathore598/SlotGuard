import sqlite3
from collections.abc import Iterator

import pytest

from slotguard.db import get_connection, init_schema, transaction
from slotguard.exceptions import (
    InactiveResourceError,
    ResourceNotFoundError,
    SlotConflictError,
    ValidationError,
)
from slotguard.service import book_slot, create_resource


@pytest.fixture
def conn() -> Iterator[sqlite3.Connection]:
    """Provide a fresh in-memory SlotGuard database per test."""
    connection = get_connection(":memory:")
    init_schema(connection)
    yield connection
    connection.close()


def test_book_slot_persists_confirmed_booking(
    conn: sqlite3.Connection,
) -> None:
    room = create_resource(conn, "Room A")
    booking = book_slot(
        conn,
        room.id,
        "  alice  ",
        1000,
        2000,
        created_at=500,
    )

    assert booking.id == 1
    assert booking.resource_id == room.id
    assert booking.user_id == "alice"
    assert booking.start_ts == 1000
    assert booking.end_ts == 2000
    assert booking.status == "CONFIRMED"
    assert booking.created_at == 500


def test_book_slot_allows_adjacent_and_other_resource(
    conn: sqlite3.Connection,
) -> None:
    room_a = create_resource(conn, "Room A")
    room_b = create_resource(conn, "Room B")

    first = book_slot(conn, room_a.id, "u1", 1000, 2000, created_at=1)
    adjacent = book_slot(conn, room_a.id, "u2", 2000, 3000, created_at=2)
    other = book_slot(conn, room_b.id, "u3", 1000, 2000, created_at=3)

    assert (first.id, adjacent.id, other.id) == (1, 2, 3)


@pytest.mark.parametrize(
    ("start_ts", "end_ts"),
    [
        (1000, 2000),
        (1500, 2500),
        (500, 1500),
        (500, 2500),
        (1200, 1800),
    ],
)
def test_book_slot_rejects_overlapping_windows(
    conn: sqlite3.Connection,
    start_ts: int,
    end_ts: int,
) -> None:
    room = create_resource(conn, "Room A")
    book_slot(conn, room.id, "u1", 1000, 2000, created_at=1)

    with pytest.raises(SlotConflictError):
        book_slot(conn, room.id, "u2", start_ts, end_ts, created_at=2)


def test_book_slot_rejects_missing_or_inactive_resource(
    conn: sqlite3.Connection,
) -> None:
    with pytest.raises(ResourceNotFoundError):
        book_slot(conn, 999, "u1", 1000, 2000, created_at=1)

    room = create_resource(conn, "Room A")
    with transaction(conn):
        conn.execute(
            "UPDATE resources SET is_active = 0 WHERE id = ?;",
            (room.id,),
        )

    with pytest.raises(InactiveResourceError):
        book_slot(conn, room.id, "u1", 1000, 2000, created_at=2)


@pytest.mark.parametrize(
    ("user_id", "start_ts", "end_ts", "created_at"),
    [
        ("   ", 1000, 2000, 1),
        ("u1", 2000, 1000, 1),
        ("u1", 1000, 2000, -1),
    ],
)
def test_book_slot_rejects_invalid_inputs(
    conn: sqlite3.Connection,
    user_id: str,
    start_ts: int,
    end_ts: int,
    created_at: int,
) -> None:
    room = create_resource(conn, "Room A")
    with pytest.raises(ValidationError):
        book_slot(
            conn,
            room.id,
            user_id,
            start_ts,
            end_ts,
            created_at=created_at,
        )


def test_db_trigger_blocks_raw_sql_and_ignores_cancelled(
    conn: sqlite3.Connection,
) -> None:
    room = create_resource(conn, "Room A")
    first = book_slot(conn, room.id, "u1", 1000, 2000, created_at=1)

    with pytest.raises(sqlite3.IntegrityError, match="SLOT_CONFLICT"):
        conn.execute(
            "INSERT INTO bookings "
            "(resource_id, user_id, start_ts, end_ts, created_at) "
            "VALUES (?, 'raw', 1500, 2500, 2);",
            (room.id,),
        )

    with transaction(conn):
        conn.execute(
            "UPDATE bookings SET status = 'CANCELLED' WHERE id = ?;",
            (first.id,),
        )

    rebooked = book_slot(conn, room.id, "u2", 1000, 2000, created_at=3)
    assert rebooked.id == 2
    assert rebooked.status == "CONFIRMED"
