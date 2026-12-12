import sqlite3
import threading
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from slotguard.db import get_connection, init_schema
from slotguard.exceptions import (
    BookingAlreadyCancelledError,
    BookingNotFoundError,
)
from slotguard.service import (
    book_slot,
    cancel_booking,
    create_resource,
    get_booking,
)


@pytest.fixture
def conn() -> Iterator[sqlite3.Connection]:
    """Provide a fresh in-memory SlotGuard database per test."""
    connection = get_connection(":memory:")
    init_schema(connection)
    yield connection
    connection.close()


def test_get_and_cancel_booking_frees_slot(
    conn: sqlite3.Connection,
) -> None:
    room = create_resource(conn, "Room A")
    booking = book_slot(conn, room.id, "u1", 1000, 2000, created_at=1)

    assert get_booking(conn, booking.id) == booking
    cancelled = cancel_booking(conn, booking.id)
    assert cancelled.status == "CANCELLED"

    rebooked = book_slot(conn, room.id, "u2", 1000, 2000, created_at=2)
    assert rebooked.id != booking.id
    assert rebooked.status == "CONFIRMED"


def test_get_and_cancel_missing_or_already_cancelled(
    conn: sqlite3.Connection,
) -> None:
    with pytest.raises(BookingNotFoundError):
        get_booking(conn, 999)
    with pytest.raises(BookingNotFoundError):
        cancel_booking(conn, 999)

    room = create_resource(conn, "Room A")
    booking = book_slot(conn, room.id, "u1", 1000, 2000, created_at=1)
    cancel_booking(conn, booking.id)

    with pytest.raises(BookingAlreadyCancelledError):
        cancel_booking(conn, booking.id)


def test_concurrent_double_cancel_allows_single_cancellation(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "cancel_race.db"
    setup_conn = get_connection(db_path)
    init_schema(setup_conn)
    room = create_resource(setup_conn, "Room A")
    booking = book_slot(setup_conn, room.id, "u1", 1000, 2000, created_at=1)
    setup_conn.close()

    workers = 8
    barrier = threading.Barrier(workers)

    def attempt(_: int) -> str:
        thread_conn = get_connection(db_path)
        try:
            barrier.wait(timeout=5)
            cancel_booking(thread_conn, booking.id)
            return "cancelled"
        except BookingAlreadyCancelledError:
            return "already_cancelled"
        finally:
            thread_conn.close()

    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(attempt, range(workers)))

    assert results.count("cancelled") == 1
    assert results.count("already_cancelled") == workers - 1
