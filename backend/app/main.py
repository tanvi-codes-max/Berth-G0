from contextlib import asynccontextmanager
from datetime import date
import os
from typing import AsyncIterator

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from app.data import STATIONS
from app.database import initialize_database
from app.schemas import BookingRequest, BookingResponse
from app.service import cancel_booking, get_booking, reserveSeats, train_search


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    initialize_database()
    yield


app = FastAPI(title="BERTH GO API", version="1.0.0", lifespan=lifespan)
cors_origins = {
    "http://localhost:5173",
    "http://127.0.0.1:5173",
}
cors_origins.update(
    origin.strip().rstrip("/")
    for origin in os.environ.get("CORS_ORIGINS", "").split(",")
    if origin.strip()
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(cors_origins),
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/stations")
def list_stations() -> list[dict[str, str]]:
    return [{"code": code, "name": name} for code, name in STATIONS.items()]


@app.get("/api/trains")
def search_trains(
    origin: str,
    destination: str,
    travel_date: date,
    passenger_count: int = Query(default=1, ge=1, le=6),
) -> list[dict]:
    return train_search(origin, destination, travel_date, passenger_count)


@app.post("/api/bookings", response_model=BookingResponse, status_code=201)
def create_booking(request: BookingRequest) -> dict:
    return reserveSeats(
        request.train_id,
        request.travel_date,
        request.travel_class,
        request.passenger_count,
        request.passenger_name,
        request.email,
    )


@app.get("/api/bookings/{pnr}", response_model=BookingResponse)
def read_booking(pnr: str) -> dict:
    return get_booking(pnr)


@app.delete("/api/bookings/{pnr}", response_model=BookingResponse)
def delete_booking(pnr: str) -> dict:
    return cancel_booking(pnr)
