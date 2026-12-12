import threading
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from slotguard.api import create_app


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    """Provide an HTTP test client backed by a fresh SQLite DB."""
    app = create_app(tmp_path / "api.db")
    with TestClient(app) as test_client:
        yield test_client


def test_health_check(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_resource_lifecycle_and_errors(client: TestClient) -> None:
    created = client.post("/resources", json={"name": "Room A"})
    assert created.status_code == 201
    resource = created.json()
    assert resource["name"] == "Room A"
    assert resource["is_active"] is True

    listed = client.get("/resources")
    assert listed.status_code == 200
    assert listed.json() == [resource]

    fetched = client.get(f"/resources/{resource['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == resource

    assert client.post("/resources", json={"name": "Room A"}).status_code == 409
    assert client.post("/resources", json={"name": "   "}).status_code == 422
    assert client.get("/resources/999").status_code == 404


def test_booking_conflict_cancel_and_rebook_flow(client: TestClient) -> None:
    room_id = client.post("/resources", json={"name": "Room A"}).json()["id"]

    first = client.post(
        "/bookings",
        json={
            "resource_id": room_id,
            "user_id": "u1",
            "start_ts": 1000,
            "end_ts": 2000,
        },
    )
    assert first.status_code == 201
    booking_id = first.json()["id"]
    assert first.json()["status"] == "CONFIRMED"

    conflict = client.post(
        "/bookings",
        json={
            "resource_id": room_id,
            "user_id": "u2",
            "start_ts": 1500,
            "end_ts": 2500,
        },
    )
    assert conflict.status_code == 409

    adjacent = client.post(
        "/bookings",
        json={
            "resource_id": room_id,
            "user_id": "u2",
            "start_ts": 2000,
            "end_ts": 3000,
        },
    )
    assert adjacent.status_code == 201

    invalid = client.post(
        "/bookings",
        json={
            "resource_id": room_id,
            "user_id": "u2",
            "start_ts": 2000,
            "end_ts": 1000,
        },
    )
    assert invalid.status_code == 422

    window_hits = client.get(
        "/bookings",
        params={"resource_id": room_id, "start_ts": 1500, "end_ts": 2000},
    )
    assert window_hits.status_code == 200
    assert [b["id"] for b in window_hits.json()] == [booking_id]

    cancelled = client.post(f"/bookings/{booking_id}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"

    assert client.post(f"/bookings/{booking_id}/cancel").status_code == 409

    rebooked = client.post(
        "/bookings",
        json={
            "resource_id": room_id,
            "user_id": "u3",
            "start_ts": 1000,
            "end_ts": 2000,
        },
    )
    assert rebooked.status_code == 201
    assert client.get("/bookings/999").status_code == 404
    assert client.post("/bookings/999/cancel").status_code == 404


def test_concurrent_http_bookings_allow_single_winner(
    client: TestClient,
) -> None:
    room_id = client.post("/resources", json={"name": "Room A"}).json()["id"]
    workers = 8
    barrier = threading.Barrier(workers)

    def attempt(idx: int) -> int:
        barrier.wait(timeout=5)
        res = client.post(
            "/bookings",
            json={
                "resource_id": room_id,
                "user_id": f"user-{idx}",
                "start_ts": 1000,
                "end_ts": 2000,
            },
        )
        return res.status_code

    with ThreadPoolExecutor(max_workers=workers) as pool:
        statuses = list(pool.map(attempt, range(workers)))

    assert statuses.count(201) == 1
    assert statuses.count(409) == workers - 1
    assert len(client.get("/bookings", params={"resource_id": room_id}).json()) == 1
