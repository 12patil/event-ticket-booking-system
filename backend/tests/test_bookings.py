"""
TDD — Booking endpoint tests.
Written BEFORE implementing the endpoints (RED phase).
"""
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.booking import Booking
from app.models.event import Event
from app.models.user import User

pytestmark = pytest.mark.asyncio


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
async def create_future_event(db: AsyncSession, seats: int = 100, price: float = 500.0) -> Event:
    """Insert a future event directly into the DB for booking tests."""
    event = Event(
        id=str(uuid.uuid4()),
        event_code=f"BK-{uuid.uuid4().hex[:6].upper()}",
        name="Bookable Event",
        venue="Test Arena",
        category="concert",
        event_datetime=datetime.now(timezone.utc) + timedelta(days=30),
        ticket_price=price,
        seats_available=seats,
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return event


async def create_past_event(db: AsyncSession) -> Event:
    """Insert a past event directly into the DB."""
    event = Event(
        id=str(uuid.uuid4()),
        event_code=f"PAST-{uuid.uuid4().hex[:6].upper()}",
        name="Past Event",
        venue="Old Hall",
        category="theatre",
        event_datetime=datetime.now(timezone.utc) - timedelta(days=1),
        ticket_price=100.0,
        seats_available=50,
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return event


# ---------------------------------------------------------------------------
# Booking creation tests
# ---------------------------------------------------------------------------
class TestBookTickets:
    async def test_successful_booking_decrements_seats(
        self, client: AsyncClient, user_token: str, db_session: AsyncSession
    ):
        """A successful booking decreases seats_available by the number of tickets booked."""
        event = await create_future_event(db_session, seats=10)
        response = await client.post(
            f"/api/events/{event.id}/book",
            json={"tickets": 3},
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 201
        # Reload event from DB and check seats
        await db_session.refresh(event)
        assert event.seats_available == 7

    async def test_booking_stores_correct_total_price(
        self, client: AsyncClient, user_token: str, db_session: AsyncSession
    ):
        """The booking record stores total_price = ticket_price × tickets."""
        event = await create_future_event(db_session, seats=20, price=250.0)
        response = await client.post(
            f"/api/events/{event.id}/book",
            json={"tickets": 4},
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 201
        data = response.json()
        assert float(data["total_price"]) == 1000.0  # 250 × 4

    async def test_booking_zero_tickets_rejected(
        self, client: AsyncClient, user_token: str, db_session: AsyncSession
    ):
        """Booking 0 tickets is rejected with 422 Unprocessable Entity."""
        event = await create_future_event(db_session)
        response = await client.post(
            f"/api/events/{event.id}/book",
            json={"tickets": 0},
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 422

    async def test_booking_negative_tickets_rejected(
        self, client: AsyncClient, user_token: str, db_session: AsyncSession
    ):
        """Booking a negative number of tickets is rejected with 422."""
        event = await create_future_event(db_session)
        response = await client.post(
            f"/api/events/{event.id}/book",
            json={"tickets": -5},
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 422

    async def test_booking_more_than_available_rejected(
        self, client: AsyncClient, user_token: str, db_session: AsyncSession
    ):
        """Booking more tickets than available returns 400 and seats do not change."""
        event = await create_future_event(db_session, seats=5)
        response = await client.post(
            f"/api/events/{event.id}/book",
            json={"tickets": 10},
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 400
        await db_session.refresh(event)
        assert event.seats_available == 5  # unchanged

    async def test_booking_past_event_rejected(
        self, client: AsyncClient, user_token: str, db_session: AsyncSession
    ):
        """Attempting to book a past event returns 400."""
        event = await create_past_event(db_session)
        response = await client.post(
            f"/api/events/{event.id}/book",
            json={"tickets": 1},
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 400
        assert "passed" in response.json()["detail"].lower()

    async def test_booking_status_is_confirmed(
        self, client: AsyncClient, user_token: str, db_session: AsyncSession
    ):
        """A new booking has status 'confirmed'."""
        event = await create_future_event(db_session)
        response = await client.post(
            f"/api/events/{event.id}/book",
            json={"tickets": 1},
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 201
        assert response.json()["status"] == "confirmed"


# ---------------------------------------------------------------------------
# My bookings tests
# ---------------------------------------------------------------------------
class TestMyBookings:
    async def test_get_my_bookings_returns_only_own_bookings(
        self,
        client: AsyncClient,
        user_token: str,
        another_user_token: str,
        db_session: AsyncSession,
    ):
        """GET /api/bookings/me returns only the authenticated user's bookings."""
        event = await create_future_event(db_session)

        # User 1 books
        await client.post(
            f"/api/events/{event.id}/book",
            json={"tickets": 1},
            headers={"Authorization": f"Bearer {user_token}"},
        )
        # User 2 books a different event
        event2 = await create_future_event(db_session)
        await client.post(
            f"/api/events/{event2.id}/book",
            json={"tickets": 1},
            headers={"Authorization": f"Bearer {another_user_token}"},
        )

        # User 1 should only see their own booking
        response = await client.get(
            "/api/bookings/me",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 200
        bookings = response.json()
        assert len(bookings) == 1
        assert bookings[0]["event_id"] == event.id

    async def test_my_bookings_requires_auth(self, client: AsyncClient):
        """GET /api/bookings/me without a token is rejected."""
        response = await client.get("/api/bookings/me")
        assert response.status_code in (401, 403)


# ---------------------------------------------------------------------------
# Cancellation tests
# ---------------------------------------------------------------------------
class TestCancelBooking:
    async def _make_booking(
        self, client: AsyncClient, event_id: str, token: str, tickets: int = 2
    ) -> str:
        """Helper: book tickets and return the booking ID."""
        response = await client.post(
            f"/api/events/{event_id}/book",
            json={"tickets": tickets},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 201
        return response.json()["id"]

    async def test_cancel_booking_marks_cancelled_and_restores_seats(
        self, client: AsyncClient, user_token: str, db_session: AsyncSession
    ):
        """Cancelling a booking sets status=cancelled and restores seats to the event."""
        event = await create_future_event(db_session, seats=10)
        booking_id = await self._make_booking(client, event.id, user_token, tickets=3)
        await db_session.refresh(event)
        assert event.seats_available == 7

        cancel_response = await client.post(
            f"/api/bookings/{booking_id}/cancel",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert cancel_response.status_code == 200
        assert cancel_response.json()["status"] == "cancelled"

        await db_session.refresh(event)
        assert event.seats_available == 10  # fully restored

    async def test_cancel_another_users_booking_rejected(
        self,
        client: AsyncClient,
        user_token: str,
        another_user_token: str,
        db_session: AsyncSession,
    ):
        """A user cannot cancel another user's booking; returns 403."""
        event = await create_future_event(db_session)
        # User 1 books
        booking_id = await self._make_booking(client, event.id, user_token)

        # User 2 tries to cancel user 1's booking
        response = await client.post(
            f"/api/bookings/{booking_id}/cancel",
            headers={"Authorization": f"Bearer {another_user_token}"},
        )
        assert response.status_code == 403

    async def test_cancel_already_cancelled_booking_rejected(
        self, client: AsyncClient, user_token: str, db_session: AsyncSession
    ):
        """Attempting to cancel a booking that is already cancelled returns 400."""
        event = await create_future_event(db_session)
        booking_id = await self._make_booking(client, event.id, user_token)

        # First cancel succeeds
        await client.post(
            f"/api/bookings/{booking_id}/cancel",
            headers={"Authorization": f"Bearer {user_token}"},
        )

        # Second cancel should fail
        response = await client.post(
            f"/api/bookings/{booking_id}/cancel",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 400
        assert "already been cancelled" in response.json()["detail"].lower()

    async def test_cancel_after_event_started_rejected(
        self, client: AsyncClient, user_token: str, db_session: AsyncSession
    ):
        """Attempting to cancel a booking after the event has started returns 400."""
        # Insert a booking for a past event directly into the DB
        # (we can't book it via API, so we insert the booking record manually)
        past_event = Event(
            id=str(uuid.uuid4()),
            event_code=f"PAST-{uuid.uuid4().hex[:6].upper()}",
            name="Already Started",
            venue="Venue",
            category="conference",
            event_datetime=datetime.now(timezone.utc) - timedelta(hours=1),
            ticket_price=200.0,
            seats_available=50,
        )
        db_session.add(past_event)
        await db_session.flush()

        from app.models.user import User as UserModel
        from sqlalchemy import select
        # Get the regular_user's id from the token (we need to find the user in the db)
        # We'll create a fresh user for this test
        test_user = User(
            id=str(uuid.uuid4()),
            email=f"canceltest_{uuid.uuid4().hex[:6]}@test.com",
            full_name="Cancel Test User",
            hashed_password="hashed",
            is_admin=False,
        )
        db_session.add(test_user)
        await db_session.flush()

        from app.core.security import create_access_token
        test_token = create_access_token({"sub": test_user.id, "is_admin": False})

        past_booking = Booking(
            id=str(uuid.uuid4()),
            user_id=test_user.id,
            event_id=past_event.id,
            tickets=1,
            total_price=200.0,
            status="confirmed",
        )
        db_session.add(past_booking)
        await db_session.commit()

        response = await client.post(
            f"/api/bookings/{past_booking.id}/cancel",
            headers={"Authorization": f"Bearer {test_token}"},
        )
        assert response.status_code == 400
        assert "started" in response.json()["detail"].lower()


# ---------------------------------------------------------------------------
# Add seats tests
# ---------------------------------------------------------------------------
class TestAddSeats:
    async def test_admin_can_add_seats(
        self, client: AsyncClient, admin_token: str, sample_event: Event, db_session: AsyncSession
    ):
        """Admin can POST /api/events/:id/add-seats and seats_available increases."""
        original_seats = sample_event.seats_available
        response = await client.post(
            f"/api/events/{sample_event.id}/add-seats",
            json={"seats": 50},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        assert response.json()["seats_available"] == original_seats + 50

    async def test_non_admin_cannot_add_seats(
        self, client: AsyncClient, user_token: str, sample_event: Event
    ):
        """A regular user cannot add seats; returns 403."""
        response = await client.post(
            f"/api/events/{sample_event.id}/add-seats",
            json={"seats": 10},
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 403

    async def test_add_zero_seats_rejected(
        self, client: AsyncClient, admin_token: str, sample_event: Event
    ):
        """Adding 0 seats returns 422."""
        response = await client.post(
            f"/api/events/{sample_event.id}/add-seats",
            json={"seats": 0},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 422
