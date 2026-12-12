"""Business logic for ticket bookings."""
import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.booking import Booking
from app.models.event import Event
from app.models.user import User
from app.services.event_service import get_event_or_404


async def _get_booking_or_404(db: AsyncSession, booking_id: str) -> Booking:
    """Fetch a booking by ID or raise HTTP 404."""
    result = await db.execute(
        select(Booking).where(Booking.id == booking_id)
    )
    booking = result.scalar_one_or_none()
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")
    return booking


async def book_tickets(db: AsyncSession, event_id: str, tickets: int, user: User) -> Booking:
    """
    Book tickets for an event.
    - Validates the event exists and is in the future.
    - Validates enough seats are available.
    - Uses SELECT FOR UPDATE to prevent race conditions.
    - Records total_price at the time of booking.
    """
    # Lock the event row to prevent concurrent seat conflicts
    result = await db.execute(
        select(Event).where(Event.id == event_id).with_for_update()
    )
    event = result.scalar_one_or_none()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")

    # Business rule: cannot book a past event
    if event.event_datetime <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot book tickets for an event that has already passed",
        )

    # Business rule: cannot exceed available seats
    if tickets > event.seats_available:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Only {event.seats_available} seat(s) available, but {tickets} requested",
        )

    # Decrement seats and create the booking record
    event.seats_available -= tickets
    total_price = float(event.ticket_price) * tickets

    booking = Booking(
        id=str(uuid.uuid4()),
        user_id=user.id,
        event_id=event.id,
        tickets=tickets,
        total_price=total_price,
        status="confirmed",
    )
    db.add(booking)
    await db.commit()
    await db.refresh(booking)
    return booking


async def get_my_bookings(db: AsyncSession, user: User) -> list[Booking]:
    """Return all bookings for the current user, most recent first."""
    result = await db.execute(
        select(Booking)
        .where(Booking.user_id == user.id)
        .order_by(Booking.booked_at.desc())
    )
    return result.scalars().all()


async def cancel_booking(db: AsyncSession, booking_id: str, user: User) -> Booking:
    """
    Cancel a booking.
    - Only the owner can cancel.
    - Cannot cancel an already-cancelled booking.
    - Cannot cancel after the event has started.
    - Restores seats to the event on successful cancellation.
    """
    booking = await _get_booking_or_404(db, booking_id)

    # Only the booking owner can cancel
    if booking.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only cancel your own bookings",
        )

    # Cannot cancel twice
    if booking.status == "cancelled":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This booking has already been cancelled",
        )

    # Cannot cancel after event has started
    event = booking.event
    if event.event_datetime <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot cancel a booking after the event has started",
        )

    # Mark cancelled and restore seats
    booking.status = "cancelled"
    event.seats_available += booking.tickets

    await db.commit()
    await db.refresh(booking)
    return booking


async def add_seats(db: AsyncSession, event_id: str, seats: int) -> Event:
    """Add seats to an event (admin only)."""
    event = await get_event_or_404(db, event_id)
    event.seats_available += seats
    await db.commit()
    await db.refresh(event)
    return event
