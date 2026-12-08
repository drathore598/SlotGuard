import sqlite3
from collections.abc import Iterator

import pytest

from slotguard.db import get_connection, init_schema, transaction
from slotguard.exceptions import (
    ResourceAlreadyExistsError,
    ResourceNotFoundError,
    ValidationError,
)
from slotguard.service import create_resource, get_resource, list_resources


@pytest.fixture
def conn() -> Iterator[sqlite3.Connection]:
    """Provide a fresh in-memory SlotGuard database per test."""
    connection = get_connection(":memory:")
    init_schema(connection)
    yield connection
    connection.close()


def test_create_and_get_resource(conn: sqlite3.Connection) -> None:
    created = create_resource(conn, "  Room A  ")

    assert created.id == 1
    assert created.name == "Room A"
    assert created.is_active is True
    assert get_resource(conn, created.id) == created


def test_create_resource_rejects_blank_name(conn: sqlite3.Connection) -> None:
    with pytest.raises(ValidationError):
        create_resource(conn, "   ")


def test_create_resource_rejects_duplicate_name(
    conn: sqlite3.Connection,
) -> None:
    create_resource(conn, "Room A")

    with pytest.raises(ResourceAlreadyExistsError):
        create_resource(conn, "Room A")


def test_get_resource_missing_raises_not_found(
    conn: sqlite3.Connection,
) -> None:
    with pytest.raises(ResourceNotFoundError):
        get_resource(conn, 999)


def test_list_resources_and_active_only(conn: sqlite3.Connection) -> None:
    room_a = create_resource(conn, "Room A")
    room_b = create_resource(conn, "Room B")
    with transaction(conn):
        conn.execute(
            "UPDATE resources SET is_active = 0 WHERE id = ?;",
            (room_b.id,),
        )

    all_items = list_resources(conn)
    active_items = list_resources(conn, active_only=True)

    assert [r.name for r in all_items] == ["Room A", "Room B"]
    assert active_items == [room_a]


def test_transaction_rolls_back_on_error(conn: sqlite3.Connection) -> None:
    with pytest.raises(RuntimeError), transaction(conn):
        conn.execute("INSERT INTO resources (name) VALUES ('Temp');")
        raise RuntimeError("boom")

    assert list_resources(conn) == []
