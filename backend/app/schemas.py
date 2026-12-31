from datetime import date
import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.data import CLASSES


class BookingRequest(BaseModel):
    train_id: str = Field(min_length=1)
    travel_date: date
    travel_class: Literal[CLASSES[0], CLASSES[1], CLASSES[2]]
    passenger_count: int = Field(ge=1, le=6)
    passenger_name: str = Field(min_length=2, max_length=80)
    email: str = Field(min_length=5, max_length=254)

    @field_validator("passenger_name")
    @classmethod
    def validate_passenger_name(cls, value: str) -> str:
        name = value.strip()
        if len(name) < 2:
            raise ValueError("Passenger name must contain at least 2 characters")
        return name

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        email = value.strip()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            raise ValueError("Enter a valid email address")
        return email


class BookingResponse(BaseModel):
    pnr: str
    train_id: str
    travel_date: date
    travel_class: str
    passenger_count: int
    passenger_name: str
    email: str
    status: str
    queue_position: int | None = None
