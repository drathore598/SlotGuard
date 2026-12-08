import sqlite3

from slotguard.db import transaction
from slotguard.exceptions import (
    ResourceAlreadyExistsError,
    ResourceNotFoundError,
    ValidationError,
)
from slotguard.models import Resource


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
