from concurrent.futures import ThreadPoolExecutor
from datetime import date

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.database import database_connection, initialize_database
from app.main import app
from app.service import cancel_booking, get_booking, reserveSeats, train_search


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "test.sqlite3"))
    initialize_database()


def reserve(passengers=1, travel_class="SL"):
    return reserveSeats(
        "coastal-express",
        date.today(),
        travel_class,
        passengers,
        "Asha Rao",
        "asha@example.test",
    )


def set_capacity(capacity, travel_class="SL"):
    with database_connection() as connection:
        connection.execute(
            """
            INSERT OR REPLACE INTO inventory
                (train_id, travel_date, travel_class, confirmed_capacity, confirmed_count)
            VALUES ('coastal-express', ?, ?, ?, 0)
            """,
            (date.today().isoformat(), travel_class, capacity),
        )


def test_fifo_waitlist_promotes_rac_then_waitlist():
    set_capacity(1)
    confirmed = reserve()
    first_rac = reserve()
    second_rac = reserve()
    waiting = reserve()
    assert confirmed["status"] == "CONFIRMED"
    assert first_rac["status"] == "RAC"
    assert second_rac["status"] == "RAC"
    assert waiting["status"] == "WL-1"

    cancel_booking(confirmed["pnr"])
    assert get_booking(first_rac["pnr"])["status"] == "CONFIRMED"
    assert get_booking(second_rac["pnr"])["status"] == "RAC"
    assert get_booking(waiting["pnr"])["status"] == "RAC"

    cancel_booking(second_rac["pnr"])
    assert get_booking(waiting["pnr"])["status"] == "RAC"
    cancel_booking(first_rac["pnr"])
    assert get_booking(waiting["pnr"])["status"] == "CONFIRMED"


def test_waitlist_positions_compact_after_cancellation():
    set_capacity(1)
    reserve()
    reserve()
    reserve()
    first = reserve()
    second = reserve()
    cancel_booking(first["pnr"])
    assert get_booking(second["pnr"])["status"] == "WL-1"


def test_new_booking_does_not_bypass_an_older_group_waiting_for_capacity():
    set_capacity(1)
    confirmed = reserve()
    reserve()
    reserve()
    larger_waiting_group = reserve(passengers=2)
    cancel_booking(confirmed["pnr"])

    new_booking = reserve()
    assert larger_waiting_group["status"] == "WL-1"
    assert new_booking["status"] == "WL-2"


def test_concurrent_reservations_do_not_overbook_confirmed_seats():
    set_capacity(2)
    with ThreadPoolExecutor(max_workers=8) as pool:
        bookings = list(pool.map(lambda _: reserve(), range(8)))
    assert all(len(booking["pnr"]) == 10 and booking["pnr"].isdigit() for booking in bookings)
    assert len({booking["pnr"] for booking in bookings}) == len(bookings)
    assert sum(booking["status"] == "CONFIRMED" for booking in bookings) == 2
    assert sum(booking["status"] == "RAC" for booking in bookings) == 2
    assert sum(booking["status"].startswith("WL-") for booking in bookings) == 4
    with database_connection() as connection:
        count = connection.execute(
            """
            SELECT confirmed_count FROM inventory
            WHERE train_id = 'coastal-express' AND travel_date = ? AND travel_class = 'SL'
            """,
            (date.today().isoformat(),),
        ).fetchone()["confirmed_count"]
    assert count == 2


def test_invalid_route_and_past_date_are_rejected():
    with pytest.raises(HTTPException) as invalid_route:
        train_search("MUM", "MUM", date.today(), 1)
    assert invalid_route.value.status_code == 422

    with pytest.raises(HTTPException) as past_date:
        train_search("MUM", "PUN", date(2000, 1, 1), 1)
    assert past_date.value.status_code == 422


def test_booking_request_validates_name_and_email():
    from pydantic import ValidationError

    from app.schemas import BookingRequest

    payload = {
        "train_id": "coastal-express",
        "travel_date": date.today().isoformat(),
        "travel_class": "SL",
        "passenger_count": 1,
        "passenger_name": "  ",
        "email": "not-an-email",
    }
    with pytest.raises(ValidationError):
        BookingRequest(**payload)


def test_booking_api_creates_looks_up_and_cancels_a_pnr():
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}
        response = client.post(
            "/api/bookings",
            json={
                "train_id": "coastal-express",
                "travel_date": date.today().isoformat(),
                "travel_class": "SL",
                "passenger_count": 1,
                "passenger_name": "Asha Rao",
                "email": "asha@example.test",
            },
        )
        assert response.status_code == 201
        booking = response.json()
        assert booking["status"] == "CONFIRMED"
        assert client.get(f"/api/bookings/{booking['pnr']}").json()["pnr"] == booking["pnr"]
        cancelled = client.delete(f"/api/bookings/{booking['pnr']}")
        assert cancelled.status_code == 200
        assert cancelled.json()["status"] == "CANCELLED"
