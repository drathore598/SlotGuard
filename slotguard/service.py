import sqlite3
import time

from slotguard.db import transaction
from slotguard.exceptions import (
    BookingNotFoundError,
    InactiveResourceError,
    ResourceAlreadyExistsError,
    ResourceNotFoundError,
    SlotConflictError,
    ValidationError,
)
from slotguard.models import Booking, Resource
from slotguard.rules import ensure_cancellable, validate_window


def _row_to_resource(row: sqlite3.Row) -> Resource:
    """Convert a SQLite row into a Resource dataclass."""
    return Resource(
        id=int(row["id"]), name=str(row["name"]), is_active=bool(row["is_active"])
    )


def create_resource(conn: sqlite3.Connection, name: str) -> Resource:
    """Create and persist a new bookable resource."""
    clean_name = name.strip()
    if not clean_name:
        raise ValidationError("Resource name must not be empty.")

    sql = "INSERT INTO resources (name) VALUES(?) RETURNING id, name, is_active;"
    try:
        with transaction(conn):
            row = conn.execute(sql, (clean_name,)).fetchone()
    except sqlite3.IntegrityError as exc:
        if "UNIQUE" in str(exc).upper():
            msg = f"Resource '{clean_name}' already exists."
            raise ResourceAlreadyExistsError(msg) from exc
        raise
    return _row_to_resource(row)


def get_resource(conn: sqlite3.Connection, resource_id: int) -> Resource:
    """Fetch a single resource by primary key."""
    row = conn.execute(
        "SELECT id, name, is_active FROM resources WHERE id = ?;",
        (resource_id,),
    ).fetchone()
    if row is None:
        raise ResourceNotFoundError(f"Resource {resource_id} not found.")
    return _row_to_resource(row)


def list_resources(
    conn: sqlite3.Connection,
    *,
    active_only: bool = False,
) -> list[Resource]:
    """List resources ordered by id, optionally filtering inactive ones."""
    sql = "SELECT id, name, is_active FROM resources"
    if active_only:
        sql += " WHERE is_active = 1"
    sql += " ORDER BY id ASC;"
    rows = conn.execute(sql).fetchall()
    return [_row_to_resource(row) for row in rows]


def _row_to_booking(row: sqlite3.Row) -> Booking:
    """Convert a SQLite row into a Booking dataclass."""
    return Booking(
        id=int(row["id"]),
        resource_id=int(row["resource_id"]),
        user_id=str(row["user_id"]),
        start_ts=int(row["start_ts"]),
        end_ts=int(row["end_ts"]),
        status=str(row["status"]),
        created_at=int(row["created_at"]),
    )


def book_slot(
    conn: sqlite3.Connection,
    resource_id: int,
    user_id: str,
    start_ts: int,
    end_ts: int,
    *,
    created_at: int | None = None,
) -> Booking:
    """Create a conflict-safe booking inside an immediate write lock."""
    clean_user_id = user_id.strip()
    if not clean_user_id:
        raise ValidationError("User id must not be empty.")
    validate_window(start_ts, end_ts)

    timestamp = int(time.time()) if created_at is None else created_at
    if timestamp < 0:
        raise ValidationError("Timestamp must be non-negative.")

    sql = (
        "INSERT INTO bookings "
        "(resource_id, user_id, start_ts, end_ts, created_at) "
        "VALUES(?, ?, ?, ?, ?) "
        "RETURNING id, resource_id, user_id, start_ts, end_ts, "
        "status, created_at;"
    )
    try:
        with transaction(conn):
            resource = get_resource(conn, resource_id)
            if not resource.is_active:
                raise InactiveResourceError(f"Resource {resource_id} is inactive.")
            row = conn.execute(
                sql,
                (resource_id, clean_user_id, start_ts, end_ts, timestamp),
            ).fetchone()
    except sqlite3.IntegrityError as exc:
        if "SLOT_CONFLICT" in str(exc):
            msg = f"Resource {resource_id} already booked in [{start_ts}, {end_ts})."
            raise SlotConflictError(msg) from exc
        raise
    return _row_to_booking(row)


def list_bookings(
    conn: sqlite3.Connection,
    resource_id: int | None = None,
    *,
    confirmed_only: bool = True,
    start_ts: int | None = None,
    end_ts: int | None = None,
) -> list[Booking]:
    """List bookings ordered by start time with optional filters."""
    if (start_ts is None) != (end_ts is None):
        raise ValidationError("Provide both start_ts and end_ts together.")
    if start_ts is not None and end_ts is not None:
        validate_window(start_ts, end_ts)
    if resource_id is not None:
        get_resource(conn, resource_id)

    sql = (
        "SELECT id, resource_id, user_id, start_ts, end_ts, "
        "status, created_at FROM bookings"
    )
    clauses: list[str] = []
    params: list[int] = []
    if resource_id is not None:
        clauses.append("resource_id = ?")
        params.append(resource_id)
    if confirmed_only:
        clauses.append("status = 'CONFIRMED'")
    if start_ts is not None and end_ts is not None:
        clauses.append("start_ts < ? AND end_ts > ?")
        params.extend((end_ts, start_ts))
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY start_ts ASC, id ASC;"
    rows = conn.execute(sql, params).fetchall()
    return [_row_to_booking(row) for row in rows]


def get_booking(conn: sqlite3.Connection, booking_id: int) -> Booking:
    """Fetch a single booking by primary key."""
    sql = (
        "SELECT id, resource_id, user_id, start_ts, end_ts, "
        "status, created_at FROM bookings WHERE id = ?;"
    )
    row = conn.execute(sql, (booking_id,)).fetchone()
    if row is None:
        raise BookingNotFoundError(f"Booking {booking_id} not found.")
    return _row_to_booking(row)


def cancel_booking(conn: sqlite3.Connection, booking_id: int) -> Booking:
    """Cancel a confirmed booking inside an immediate write lock."""
    sql = (
        "UPDATE bookings SET status = ? WHERE id = ? "
        "RETURNING id, resource_id, user_id, start_ts, end_ts, "
        "status, created_at;"
    )
    with transaction(conn):
        booking = get_booking(conn, booking_id)
        next_status = ensure_cancellable(booking.status)
        row = conn.execute(sql, (next_status, booking_id)).fetchone()
    return _row_to_booking(row)
