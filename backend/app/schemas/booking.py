"""Pydantic schemas for booking endpoints."""
from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, field_validator

from app.schemas.event import EventResponse


class BookRequest(BaseModel):
    tickets: int

    @field_validator("tickets")
    @classmethod
    def validate_tickets(cls, v: int) -> int:
        if v < 1:
            raise ValueError("Number of tickets must be at least 1")
        return v


class AddSeatsRequest(BaseModel):
    seats: int

    @field_validator("seats")
    @classmethod
    def validate_seats(cls, v: int) -> int:
        if v < 1:
            raise ValueError("Number of seats to add must be at least 1")
        return v


class BookingResponse(BaseModel):
    id: str
    user_id: str
    event_id: str
    tickets: int
    total_price: Decimal
    booked_at: datetime
    status: str
    event: Optional[EventResponse] = None

    model_config = {"from_attributes": True}
