import os
import sqlite3
from collections.abc import AsyncGenerator, Iterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Request, status
from fastapi.responses import JSONResponse

from slotguard.db import get_connection, init_schema
from slotguard.exceptions import (
    BookingAlreadyCancelledError,
    BookingNotFoundError,
    InactiveResourceError,
    ResourceAlreadyExistsError,
    ResourceNotFoundError,
    SlotConflictError,
    SlotGuardError,
    ValidationError,
)
from slotguard.models import Booking, Resource
from slotguard.schemas import (
    BookingCreate,
    BookingResponse,
    ResourceCreate,
    ResourceResponse,
)
from slotguard.service import (
    book_slot,
    cancel_booking,
    create_resource,
    get_booking,
    get_resource,
    list_bookings,
    list_resources,
)

_ERROR_STATUS: dict[type[SlotGuardError], int] = {
    ValidationError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    ResourceNotFoundError: status.HTTP_404_NOT_FOUND,
    BookingNotFoundError: status.HTTP_404_NOT_FOUND,
    ResourceAlreadyExistsError: status.HTTP_409_CONFLICT,
    InactiveResourceError: status.HTTP_409_CONFLICT,
    SlotConflictError: status.HTTP_409_CONFLICT,
    BookingAlreadyCancelledError: status.HTTP_409_CONFLICT,
}


def get_db(request: Request) -> Iterator[sqlite3.Connection]:
    """Yield a per-request SQLite connection closed after the response."""
    conn = get_connection(request.app.state.db_path, check_same_thread=False)
    try:
        yield conn
    finally:
        conn.close()


DbConn = Annotated[sqlite3.Connection, Depends(get_db)]


def create_app(db_path: str | Path | None = None) -> FastAPI:
    """Build and configure the SlotGuard FastAPI application."""
    resolved = Path(db_path or os.getenv("SLOTGUARD_DB_PATH", "slotguard.db"))

    @asynccontextmanager
    async def lifespan(fastapi_app: FastAPI) -> AsyncGenerator[None]:
        fastapi_app.state.db_path = resolved
        conn = get_connection(resolved)
        try:
            init_schema(conn)
        finally:
            conn.close()
        yield

    fastapi_app = FastAPI(title="SlotGuard", lifespan=lifespan)

    @fastapi_app.exception_handler(SlotGuardError)
    async def handle_domain_error(
        _: Request,
        exc: SlotGuardError,
    ) -> JSONResponse:
        code = _ERROR_STATUS.get(type(exc), status.HTTP_400_BAD_REQUEST)
        return JSONResponse(status_code=code, content={"detail": str(exc)})

    @fastapi_app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @fastapi_app.post(
        "/resources",
        response_model=ResourceResponse,
        status_code=status.HTTP_201_CREATED,
    )
    def create_resource_endpoint(
        payload: ResourceCreate,
        conn: DbConn,
    ) -> Resource:
        return create_resource(conn, payload.name)

    @fastapi_app.get("/resources", response_model=list[ResourceResponse])
    def list_resources_endpoint(
        conn: DbConn,
        active_only: bool = False,
    ) -> list[Resource]:
        return list_resources(conn, active_only=active_only)

    @fastapi_app.get("/resources/{resource_id}", response_model=ResourceResponse)
    def get_resource_endpoint(resource_id: int, conn: DbConn) -> Resource:
        return get_resource(conn, resource_id)

    @fastapi_app.post(
        "/bookings",
        response_model=BookingResponse,
        status_code=status.HTTP_201_CREATED,
    )
    def book_slot_endpoint(
        payload: BookingCreate,
        conn: DbConn,
    ) -> Booking:
        return book_slot(
            conn,
            payload.resource_id,
            payload.user_id,
            payload.start_ts,
            payload.end_ts,
        )

    @fastapi_app.get("/bookings", response_model=list[BookingResponse])
    def list_bookings_endpoint(
        conn: DbConn,
        resource_id: int | None = None,
        confirmed_only: bool = True,
        start_ts: int | None = None,
        end_ts: int | None = None,
    ) -> list[Booking]:
        return list_bookings(
            conn,
            resource_id=resource_id,
            confirmed_only=confirmed_only,
            start_ts=start_ts,
            end_ts=end_ts,
        )

    @fastapi_app.get("/bookings/{booking_id}", response_model=BookingResponse)
    def get_booking_endpoint(booking_id: int, conn: DbConn) -> Booking:
        return get_booking(conn, booking_id)

    @fastapi_app.post(
        "/bookings/{booking_id}/cancel",
        response_model=BookingResponse,
    )
    def cancel_booking_endpoint(booking_id: int, conn: DbConn) -> Booking:
        return cancel_booking(conn, booking_id)

    return fastapi_app


app = create_app()
