import secrets
import sqlite3
from datetime import date

from fastapi import HTTPException

from app.data import CLASSES, RAC_CAPACITY, STATIONS, TRAINS, Train
from app.database import transaction


def find_train(train_id: str) -> Train:
    for train in TRAINS:
        if train.id == train_id:
            return train
    raise HTTPException(status_code=404, detail="Train not found")


def validate_route(origin: str, destination: str, travel_date: date) -> None:
    if origin not in STATIONS or destination not in STATIONS:
        raise HTTPException(status_code=422, detail="Choose a valid origin and destination")
    if origin == destination:
        raise HTTPException(status_code=422, detail="Origin and destination must be different")
    if travel_date < date.today():
        raise HTTPException(status_code=422, detail="Travel date cannot be in the past")


def ensure_inventory(
    connection: sqlite3.Connection, train: Train, travel_date: str
) -> None:
    for travel_class in CLASSES:
        connection.execute(
            """
            INSERT OR IGNORE INTO inventory
                (train_id, travel_date, travel_class, confirmed_capacity)
            VALUES (?, ?, ?, ?)
            """,
            (train.id, travel_date, travel_class, train.capacities[travel_class]),
        )


def booking_payload(connection: sqlite3.Connection, row: sqlite3.Row) -> dict:
    queue_position = None
    status = row["status"]
    if status == "WAITLIST":
        preceding = connection.execute(
            """
            SELECT COUNT(*) AS position FROM bookings
            WHERE train_id = ? AND travel_date = ? AND travel_class = ?
              AND status = 'WAITLIST' AND queue_order <= ?
            """,
            (
                row["train_id"],
                row["travel_date"],
                row["travel_class"],
                row["queue_order"],
            ),
        ).fetchone()["position"]
        queue_position = preceding
        status = f"WL-{queue_position}"
    return {
        "pnr": row["pnr"],
        "train_id": row["train_id"],
        "travel_date": row["travel_date"],
        "travel_class": row["travel_class"],
        "passenger_count": row["passenger_count"],
        "passenger_name": row["passenger_name"],
        "email": row["email"],
        "status": status,
        "queue_position": queue_position,
    }


def train_search(
    origin: str, destination: str, travel_date: date, passenger_count: int
) -> list[dict]:
    validate_route(origin, destination, travel_date)
    if not 1 <= passenger_count <= 6:
        raise HTTPException(status_code=422, detail="Passenger count must be between 1 and 6")
    matching = [
        train for train in TRAINS
        if train.origin == origin and train.destination == destination
    ]
    results = []
    with transaction() as connection:
        for train in matching:
            ensure_inventory(connection, train, travel_date.isoformat())
            availability = {}
            for travel_class in CLASSES:
                inventory = connection.execute(
                    """
                    SELECT confirmed_capacity, confirmed_count FROM inventory
                    WHERE train_id = ? AND travel_date = ? AND travel_class = ?
                    """,
                    (train.id, travel_date.isoformat(), travel_class),
                ).fetchone()
                rac_count = connection.execute(
                    """
                    SELECT COALESCE(SUM(passenger_count), 0) AS count FROM bookings
                    WHERE train_id = ? AND travel_date = ? AND travel_class = ?
                      AND status = 'RAC'
                    """,
                    (train.id, travel_date.isoformat(), travel_class),
                ).fetchone()["count"]
                waitlist_count = connection.execute(
                    """
                    SELECT COUNT(*) AS count FROM bookings
                    WHERE train_id = ? AND travel_date = ? AND travel_class = ?
                      AND status = 'WAITLIST'
                    """,
                    (train.id, travel_date.isoformat(), travel_class),
                ).fetchone()["count"]
                pending_count = rac_count + waitlist_count
                seats_remaining = inventory["confirmed_capacity"] - inventory["confirmed_count"]
                availability[travel_class] = {
                    "fare": train.fares[travel_class],
                    "seats_remaining": seats_remaining,
                    "rac_remaining": max(RAC_CAPACITY - rac_count, 0),
                    "waitlist_count": waitlist_count,
                    "booking_status": (
                        "CONFIRMED" if pending_count == 0 and seats_remaining >= passenger_count
                        else "RAC" if waitlist_count == 0 and RAC_CAPACITY - rac_count >= passenger_count
                        else "WAITLIST"
                    ),
                }
            results.append(
                {
                    "id": train.id,
                    "number": train.number,
                    "name": train.name,
                    "origin": train.origin,
                    "origin_name": STATIONS[train.origin],
                    "destination": train.destination,
                    "destination_name": STATIONS[train.destination],
                    "departure": train.departure,
                    "arrival": train.arrival,
                    "duration": train.duration,
                    "classes": availability,
                }
            )
    return results


def next_pnr(connection: sqlite3.Connection) -> str:
    for _ in range(10):
        pnr = str(secrets.randbelow(9_000_000_000) + 1_000_000_000)
        if connection.execute("SELECT 1 FROM bookings WHERE pnr = ?", (pnr,)).fetchone() is None:
            return pnr
    raise RuntimeError("Could not generate a unique PNR")


def reserveSeats(
    train_id: str,
    travel_date: date,
    travel_class: str,
    passenger_count: int,
    passenger_name: str,
    email: str,
) -> dict:
    train = find_train(train_id)
    if travel_class not in CLASSES:
        raise HTTPException(status_code=422, detail="Choose a valid travel class")
    validate_route(train.origin, train.destination, travel_date)
    with transaction() as connection:
        ensure_inventory(connection, train, travel_date.isoformat())
        inventory = connection.execute(
            """
            SELECT confirmed_capacity, confirmed_count FROM inventory
            WHERE train_id = ? AND travel_date = ? AND travel_class = ?
            """,
            (train_id, travel_date.isoformat(), travel_class),
        ).fetchone()
        rac_count = connection.execute(
            """
            SELECT COALESCE(SUM(passenger_count), 0) AS count FROM bookings
            WHERE train_id = ? AND travel_date = ? AND travel_class = ? AND status = 'RAC'
            """,
            (train_id, travel_date.isoformat(), travel_class),
        ).fetchone()["count"]
        latest_queue_order = connection.execute(
            """
            SELECT COALESCE(MAX(queue_order), 0) AS latest FROM bookings
            WHERE train_id = ? AND travel_date = ? AND travel_class = ?
            """,
            (train_id, travel_date.isoformat(), travel_class),
        ).fetchone()["latest"]
        pending_count = connection.execute(
            """
            SELECT COUNT(*) AS count FROM bookings
            WHERE train_id = ? AND travel_date = ? AND travel_class = ?
              AND status IN ('RAC', 'WAITLIST')
            """,
            (train_id, travel_date.isoformat(), travel_class),
        ).fetchone()["count"]
        waitlist_count = connection.execute(
            """
            SELECT COUNT(*) AS count FROM bookings
            WHERE train_id = ? AND travel_date = ? AND travel_class = ? AND status = 'WAITLIST'
            """,
            (train_id, travel_date.isoformat(), travel_class),
        ).fetchone()["count"]
        seats_remaining = inventory["confirmed_capacity"] - inventory["confirmed_count"]
        if pending_count == 0 and seats_remaining >= passenger_count:
            status = "CONFIRMED"
            connection.execute(
                """
                UPDATE inventory SET confirmed_count = confirmed_count + ?
                WHERE train_id = ? AND travel_date = ? AND travel_class = ?
                """,
                (passenger_count, train_id, travel_date.isoformat(), travel_class),
            )
        elif waitlist_count == 0 and RAC_CAPACITY - rac_count >= passenger_count:
            status = "RAC"
        else:
            status = "WAITLIST"
        booking = {
            "pnr": next_pnr(connection),
            "train_id": train_id,
            "travel_date": travel_date.isoformat(),
            "travel_class": travel_class,
            "passenger_count": passenger_count,
            "passenger_name": passenger_name.strip(),
            "email": email.strip(),
            "status": status,
            "queue_order": latest_queue_order + 1,
        }
        connection.execute(
            """
            INSERT INTO bookings
                (pnr, train_id, travel_date, travel_class, passenger_count,
                 passenger_name, email, status, queue_order)
            VALUES (:pnr, :train_id, :travel_date, :travel_class, :passenger_count,
                    :passenger_name, :email, :status, :queue_order)
            """,
            booking,
        )
        return booking_payload(
            connection,
            connection.execute("SELECT * FROM bookings WHERE pnr = ?", (booking["pnr"],)).fetchone(),
        )


def promote_waiting(connection: sqlite3.Connection, train_id: str, travel_date: str, travel_class: str) -> None:
    inventory = connection.execute(
        """
        SELECT confirmed_capacity, confirmed_count FROM inventory
        WHERE train_id = ? AND travel_date = ? AND travel_class = ?
        """,
        (train_id, travel_date, travel_class),
    ).fetchone()
    seats_remaining = inventory["confirmed_capacity"] - inventory["confirmed_count"]
    waiting = connection.execute(
        """
        SELECT * FROM bookings
        WHERE train_id = ? AND travel_date = ? AND travel_class = ?
          AND status IN ('RAC', 'WAITLIST')
        ORDER BY CASE status WHEN 'RAC' THEN 0 ELSE 1 END, queue_order
        """,
        (train_id, travel_date, travel_class),
    ).fetchall()
    for booking in waiting:
        if booking["passenger_count"] > seats_remaining:
            break
        connection.execute(
            "UPDATE bookings SET status = 'CONFIRMED' WHERE pnr = ?",
            (booking["pnr"],),
        )
        connection.execute(
            """
            UPDATE inventory SET confirmed_count = confirmed_count + ?
            WHERE train_id = ? AND travel_date = ? AND travel_class = ?
            """,
            (booking["passenger_count"], train_id, travel_date, travel_class),
        )
        seats_remaining -= booking["passenger_count"]

    rac_count = connection.execute(
        """
        SELECT COALESCE(SUM(passenger_count), 0) AS count FROM bookings
        WHERE train_id = ? AND travel_date = ? AND travel_class = ? AND status = 'RAC'
        """,
        (train_id, travel_date, travel_class),
    ).fetchone()["count"]
    candidates = connection.execute(
        """
        SELECT pnr, passenger_count FROM bookings
        WHERE train_id = ? AND travel_date = ? AND travel_class = ? AND status = 'WAITLIST'
        ORDER BY queue_order
        """,
        (train_id, travel_date, travel_class),
    ).fetchall()
    for booking in candidates:
        if rac_count + booking["passenger_count"] > RAC_CAPACITY:
            break
        connection.execute("UPDATE bookings SET status = 'RAC' WHERE pnr = ?", (booking["pnr"],))
        rac_count += booking["passenger_count"]


def cancel_booking(pnr: str) -> dict:
    with transaction() as connection:
        booking = connection.execute("SELECT * FROM bookings WHERE pnr = ?", (pnr,)).fetchone()
        if booking is None:
            raise HTTPException(status_code=404, detail="Booking not found")
        if booking["status"] == "CANCELLED":
            raise HTTPException(status_code=409, detail="Booking is already cancelled")
        if booking["status"] == "CONFIRMED":
            connection.execute(
                """
                UPDATE inventory SET confirmed_count = confirmed_count - ?
                WHERE train_id = ? AND travel_date = ? AND travel_class = ?
                """,
                (
                    booking["passenger_count"],
                    booking["train_id"],
                    booking["travel_date"],
                    booking["travel_class"],
                ),
            )
        connection.execute("UPDATE bookings SET status = 'CANCELLED' WHERE pnr = ?", (pnr,))
        promote_waiting(
            connection, booking["train_id"], booking["travel_date"], booking["travel_class"]
        )
        updated = connection.execute("SELECT * FROM bookings WHERE pnr = ?", (pnr,)).fetchone()
        return booking_payload(connection, updated)


def get_booking(pnr: str) -> dict:
    with transaction() as connection:
        booking = connection.execute("SELECT * FROM bookings WHERE pnr = ?", (pnr,)).fetchone()
        if booking is None:
            raise HTTPException(status_code=404, detail="Booking not found")
        return booking_payload(connection, booking)
