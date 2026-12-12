"""Pydantic schemas for event endpoints."""
from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel, field_validator

VALID_CATEGORIES = {"concert", "conference", "sports", "theatre"}


class EventCreate(BaseModel):
    event_code: str
    name: str
    venue: str
    category: str
    event_datetime: datetime
    ticket_price: Decimal
    seats_available: int

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        if v.lower() not in VALID_CATEGORIES:
            raise ValueError(f"Category must be one of: {', '.join(sorted(VALID_CATEGORIES))}")
        return v.lower()

    @field_validator("ticket_price")
    @classmethod
    def validate_price(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("Ticket price must be greater than 0")
        return v

    @field_validator("seats_available")
    @classmethod
    def validate_seats(cls, v: int) -> int:
        if v < 1:
            raise ValueError("Seats available must be at least 1")
        return v


class EventUpdate(BaseModel):
    event_code: Optional[str] = None
    name: Optional[str] = None
    venue: Optional[str] = None
    category: Optional[str] = None
    event_datetime: Optional[datetime] = None
    ticket_price: Optional[Decimal] = None
    seats_available: Optional[int] = None

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v.lower() not in VALID_CATEGORIES:
            raise ValueError(f"Category must be one of: {', '.join(sorted(VALID_CATEGORIES))}")
        return v.lower() if v else v


class EventResponse(BaseModel):
    id: str
    event_code: str
    name: str
    venue: str
    category: str
    event_datetime: datetime
    ticket_price: Decimal
    seats_available: int
    created_at: datetime

    model_config = {"from_attributes": True}
