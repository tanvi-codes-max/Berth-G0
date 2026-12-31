import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


def database_path() -> str:
    return os.environ.get("DATABASE_PATH", "./berthgo.db")


def connect() -> sqlite3.Connection:
    path = database_path()
    if path != ":memory:":
        Path(path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=30, isolation_level=None)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 30000")
    return connection


@contextmanager
def database_connection() -> Iterator[sqlite3.Connection]:
    connection = connect()
    try:
        yield connection
    finally:
        connection.close()


def initialize_database() -> None:
    with database_connection() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS inventory (
                train_id TEXT NOT NULL,
                travel_date TEXT NOT NULL,
                travel_class TEXT NOT NULL,
                confirmed_capacity INTEGER NOT NULL,
                confirmed_count INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (train_id, travel_date, travel_class)
            );

            CREATE TABLE IF NOT EXISTS bookings (
                pnr TEXT PRIMARY KEY,
                train_id TEXT NOT NULL,
                travel_date TEXT NOT NULL,
                travel_class TEXT NOT NULL,
                passenger_count INTEGER NOT NULL,
                passenger_name TEXT NOT NULL,
                email TEXT NOT NULL,
                status TEXT NOT NULL,
                queue_order INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS idx_bookings_queue
                ON bookings (train_id, travel_date, travel_class, status, queue_order);
            """
        )


@contextmanager
def transaction() -> Iterator[sqlite3.Connection]:
    connection = connect()
    try:
        connection.execute("BEGIN IMMEDIATE")
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
