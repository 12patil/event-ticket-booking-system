"""Event management endpoints."""
from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, require_admin
from app.database import get_db
from app.schemas.event import EventCreate, EventResponse, EventUpdate
from app.services.event_service import (
    create_event,
    delete_event,
    list_upcoming_events,
    search_events,
    update_event,
)

router = APIRouter(prefix="/api/events", tags=["Events"])


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def add_event(
    data: EventCreate,
    db: AsyncSession = Depends(get_db),
    admin=Depends(require_admin),
):
    """Create a new event (admin only)."""
    return await create_event(db, data)


@router.get("", response_model=List[EventResponse])
async def get_events(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """List all upcoming events."""
    return await list_upcoming_events(db)


@router.get("/search", response_model=List[EventResponse])
async def search(
    name: Optional[str] = None,
    venue: Optional[str] = None,
    category: Optional[str] = None,
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    price_min: Optional[Decimal] = None,
    price_max: Optional[Decimal] = None,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Search upcoming events by name, venue, category, date range, or price range."""
    # Parse date strings flexibly (ISO format with or without timezone)
    parsed_date_from: Optional[datetime] = None
    parsed_date_to: Optional[datetime] = None
    if date_from:
        parsed_date_from = datetime.fromisoformat(date_from.replace(" ", "+"))
        if parsed_date_from.tzinfo is None:
            parsed_date_from = parsed_date_from.replace(tzinfo=timezone.utc)
    if date_to:
        parsed_date_to = datetime.fromisoformat(date_to.replace(" ", "+"))
        if parsed_date_to.tzinfo is None:
            parsed_date_to = parsed_date_to.replace(tzinfo=timezone.utc)

    return await search_events(db, name, venue, category, parsed_date_from, parsed_date_to, price_min, price_max)


@router.put("/{event_id}", response_model=EventResponse)
async def modify_event(
    event_id: str,
    data: EventUpdate,
    db: AsyncSession = Depends(get_db),
    admin=Depends(require_admin),
):
    """Update an event's details (admin only)."""
    return await update_event(db, event_id, data)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_event(
    event_id: str,
    db: AsyncSession = Depends(get_db),
    admin=Depends(require_admin),
):
    """Delete an event (admin only)."""
    await delete_event(db, event_id)
