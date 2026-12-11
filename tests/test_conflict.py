import sqlite3
import threading
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from slotguard.db import get_connection, init_schema, transaction
from slotguard.exceptions import (
    ResourceNotFoundError,
    SlotConflictError,
    ValidationError,
)
from slotguard.rules import intervals_overlap
from slotguard.service import book_slot, create_resource, list_bookings


@pytest.fixture
def conn() -> Iterator[sqlite3.Connection]:
    """provide a fresh in-memory SlotGuard database per test."""
    connection = get_connection(":memory:")
    init_schema(connection)
    yield connection
    connection.close()


def test_list_bookings_filters_resource_status_and_window(
    conn: sqlite3.Connection,
) -> None:
    room_a = create_resource(conn, "Room A")
    room_b = create_resource(conn, "Room B")
    b1 = book_slot(conn, room_a.id, "u1", 1000, 2000, created_at=1)
    b2 = book_slot(conn, room_a.id, "u2", 2000, 3000, created_at=2)
    b3 = book_slot(conn, room_b.id, "u3", 1500, 2500, created_at=3)
    with transaction(conn):
        conn.execute(
            "UPDATE bookings SET status = 'CANCELLED' WHERE id = ?;",
            (b2.id,),
        )

    assert list_bookings(conn) == [b1, b3]
    assert list_bookings(conn, room_a.id) == [b1]
    assert [b.id for b in list_bookings(conn, room_a.id, confirmed_only=False)] == [
        b1.id,
        b2.id,
    ]
    assert list_bookings(conn, room_a.id, start_ts=1500, end_ts=2000) == [b1]
    assert list_bookings(conn, room_a.id, start_ts=2000, end_ts=2500) == []


def test_list_bookings_rejects_bad_resource_or_partial_window(
    conn: sqlite3.Connection,
) -> None:
    room = create_resource(conn, "Room A")
    with pytest.raises(ResourceNotFoundError):
        list_bookings(conn, 999)
    with pytest.raises(ValidationError):
        list_bookings(conn, room.id, start_ts=1000)
    with pytest.raises(ValidationError):
        list_bookings(conn, room.id, start_ts=2000, end_ts=1000)


def test_concurrent_same_slot_allows_single_winner(tmp_path: Path) -> None:
    db_path = tmp_path / "slotguard.db"
    setup_conn = get_connection(db_path)
    init_schema(setup_conn)
    room = create_resource(setup_conn, "Room A")
    setup_conn.close()

    workers = 10
    barrier = threading.Barrier(workers)

    def attempt(idx: int) -> str:
        thread_conn = get_connection(db_path)
        try:
            barrier.wait(timeout=5)
            book_slot(
                thread_conn,
                room.id,
                f"user-{idx}",
                1000,
                2000,
                created_at=100 + idx,
            )
            return "booked"
        except SlotConflictError:
            return "conflict"
        finally:
            thread_conn.close()

    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(attempt, range(workers)))

    assert results.count("booked") == 1
    assert results.count("conflict") == workers - 1

    verify_conn = get_connection(db_path)
    try:
        rows = list_bookings(verify_conn, room.id)
        assert len(rows) == 1
    finally:
        verify_conn.close()


def test_concurrent_overlapping_windows_preserve_invariant(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "slotguard_mix.db"
    setup_conn = get_connection(db_path)
    init_schema(setup_conn)
    room = create_resource(setup_conn, "Room A")
    setup_conn.close()
    windows = [
        (1000, 2000),
        (1500, 2500),
        (2000, 3000),
        (1000, 2000),
        (1500, 2500),
        (2000, 3000),
    ]
    barrier = threading.Barrier(len(windows))

    def attempt(item: tuple[int, tuple[int, int]]) -> str:
        idx, (start_ts, end_ts) = item
        thread_conn = get_connection(db_path)
        try:
            barrier.wait(timeout=5)
            book_slot(
                thread_conn,
                room.id,
                f"user-{idx}",
                start_ts,
                end_ts,
                created_at=200 + idx,
            )
            return "booked"
        except SlotConflictError:
            return "conflict"
        finally:
            thread_conn.close()

    with ThreadPoolExecutor(max_workers=len(windows)) as pool:
        results = list(pool.map(attempt, enumerate(windows)))

    verify_conn = get_connection(db_path)
    try:
        persisted = list_bookings(verify_conn, room.id)
    finally:
        verify_conn.close()

    assert 1 <= len(persisted) <= 2
    assert results.count("booked") == len(persisted)
    assert results.count("conflict") == len(windows) - len(persisted)
    for i, first in enumerate(persisted):
        for second in persisted[i + 1 :]:
            assert not intervals_overlap(
                first.start_ts,
                first.end_ts,
                second.start_ts,
                second.end_ts,
            )
