"""Business logic for event management."""
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event
from app.schemas.event import EventCreate, EventUpdate


async def get_event_or_404(db: AsyncSession, event_id: str) -> Event:
    """Fetch an event by ID or raise HTTP 404."""
    result = await db.execute(select(Event).where(Event.id == event_id))
    event = result.scalar_one_or_none()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    return event


async def _check_unique_code(db: AsyncSession, event_code: str, exclude_id: Optional[str] = None):
    """Raise 409 if event_code is already in use by another event."""
    query = select(Event).where(Event.event_code == event_code)
    if exclude_id:
        query = query.where(Event.id != exclude_id)
    result = await db.execute(query)
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"An event with code '{event_code}' already exists",
        )


async def create_event(db: AsyncSession, data: EventCreate) -> Event:
    """Create a new event. Raises 409 if event_code already exists."""
    await _check_unique_code(db, data.event_code)

    event = Event(
        id=str(uuid.uuid4()),
        event_code=data.event_code,
        name=data.name,
        venue=data.venue,
        category=data.category,
        event_datetime=data.event_datetime,
        ticket_price=data.ticket_price,
        seats_available=data.seats_available,
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return event


async def list_upcoming_events(db: AsyncSession) -> list[Event]:
    """Return all events whose datetime is in the future, ordered by date."""
    now = datetime.now(timezone.utc)
    result = await db.execute(
        select(Event)
        .where(Event.event_datetime > now)
        .order_by(Event.event_datetime)
    )
    return result.scalars().all()


async def search_events(
    db: AsyncSession,
    name: Optional[str] = None,
    venue: Optional[str] = None,
    category: Optional[str] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    price_min: Optional[Decimal] = None,
    price_max: Optional[Decimal] = None,
) -> list[Event]:
    """Search events with optional filters. Only future events are returned."""
    now = datetime.now(timezone.utc)
    filters = [Event.event_datetime > now]

    if name:
        filters.append(Event.name.ilike(f"%{name}%"))
    if venue:
        filters.append(Event.venue.ilike(f"%{venue}%"))
    if category:
        filters.append(Event.category == category.lower())
    if date_from:
        filters.append(Event.event_datetime >= date_from)
    if date_to:
        filters.append(Event.event_datetime <= date_to)
    if price_min is not None:
        filters.append(Event.ticket_price >= price_min)
    if price_max is not None:
        filters.append(Event.ticket_price <= price_max)

    result = await db.execute(
        select(Event).where(and_(*filters)).order_by(Event.event_datetime)
    )
    return result.scalars().all()


async def update_event(db: AsyncSession, event_id: str, data: EventUpdate) -> Event:
    """Update an event's fields. Raises 409 on duplicate event_code."""
    event = await get_event_or_404(db, event_id)

    if data.event_code is not None and data.event_code != event.event_code:
        await _check_unique_code(db, data.event_code, exclude_id=event_id)

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(event, field, value)

    await db.commit()
    await db.refresh(event)
    return event


async def delete_event(db: AsyncSession, event_id: str) -> None:
    """Delete an event by ID. Raises 404 if not found."""
    event = await get_event_or_404(db, event_id)
    await db.delete(event)
    await db.commit()
