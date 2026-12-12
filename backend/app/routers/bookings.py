"""Booking endpoints: book tickets, view bookings, cancel, add seats."""
from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, require_admin
from app.database import get_db
from app.schemas.booking import AddSeatsRequest, BookRequest, BookingResponse
from app.schemas.event import EventResponse
from app.services.booking_service import (
    add_seats,
    book_tickets,
    cancel_booking,
    get_my_bookings,
)

router = APIRouter(tags=["Bookings"])


@router.post(
    "/api/events/{event_id}/book",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED,
)
async def book_event(
    event_id: str,
    data: BookRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Book tickets for an event."""
    return await book_tickets(db, event_id, data.tickets, current_user)


@router.post(
    "/api/events/{event_id}/add-seats",
    response_model=EventResponse,
    status_code=status.HTTP_200_OK,
)
async def add_event_seats(
    event_id: str,
    data: AddSeatsRequest,
    db: AsyncSession = Depends(get_db),
    admin=Depends(require_admin),
):
    """Add seats to an event (admin only)."""
    return await add_seats(db, event_id, data.seats)


@router.get("/api/bookings/me", response_model=List[BookingResponse])
async def my_bookings(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Get all bookings for the currently logged-in user."""
    return await get_my_bookings(db, current_user)


@router.post("/api/bookings/{booking_id}/cancel", response_model=BookingResponse)
async def cancel(
    booking_id: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Cancel a booking (only the booking owner, only before the event starts)."""
    return await cancel_booking(db, booking_id, current_user)
