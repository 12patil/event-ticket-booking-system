"""
TDD — Event endpoint tests.
Written BEFORE implementing the endpoints (RED phase).
"""
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event

pytestmark = pytest.mark.asyncio

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def future_event_payload(suffix: str = "") -> dict:
    """Return a valid event creation payload with a unique event_code."""
    code = f"EVT-{uuid.uuid4().hex[:6].upper()}{suffix}"
    return {
        "event_code": code,
        "name": f"Test Event {suffix}",
        "venue": "Test Venue",
        "category": "concert",
        "event_datetime": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
        "ticket_price": 250.00,
        "seats_available": 50,
    }


class TestCreateEvent:
    async def test_admin_can_create_event(self, client: AsyncClient, admin_token: str):
        """Admin can POST /api/events and get back a 201 with event data."""
        payload = future_event_payload("create")
        response = await client.post(
            "/api/events",
            json=payload,
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["event_code"] == payload["event_code"]
        assert data["name"] == payload["name"]
        assert "id" in data

    async def test_duplicate_event_code_rejected(self, client: AsyncClient, admin_token: str):
        """Creating two events with the same event_code returns 409."""
        payload = future_event_payload("dup")
        headers = {"Authorization": f"Bearer {admin_token}"}
        first = await client.post("/api/events", json=payload, headers=headers)
        assert first.status_code == 201

        second = await client.post("/api/events", json=payload, headers=headers)
        assert second.status_code == 409
        assert "already exists" in second.json()["detail"].lower()

    async def test_non_admin_cannot_create_event(self, client: AsyncClient, user_token: str):
        """A regular user attempting POST /api/events gets 403 Forbidden."""
        response = await client.post(
            "/api/events",
            json=future_event_payload("nonadmin"),
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 403

    async def test_unauthenticated_cannot_create_event(self, client: AsyncClient):
        """No token → 403 (HTTPBearer returns 403 when header missing)."""
        response = await client.post("/api/events", json=future_event_payload("unauth"))
        assert response.status_code in (401, 403)

    async def test_invalid_category_rejected(self, client: AsyncClient, admin_token: str):
        """Submitting an invalid category value returns 422."""
        payload = future_event_payload("cat")
        payload["category"] = "opera"
        response = await client.post(
            "/api/events",
            json=payload,
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 422


class TestListEvents:
    async def test_list_events_returns_only_future_events(
        self, client: AsyncClient, admin_token: str, user_token: str, db_session: AsyncSession
    ):
        """GET /api/events returns only events whose datetime is in the future."""
        # Insert a past event directly into DB
        past_event = Event(
            id=str(uuid.uuid4()),
            event_code=f"PAST-{uuid.uuid4().hex[:4].upper()}",
            name="Past Event",
            venue="Old Hall",
            category="theatre",
            event_datetime=datetime.now(timezone.utc) - timedelta(days=1),
            ticket_price=100.00,
            seats_available=0,
        )
        db_session.add(past_event)
        await db_session.commit()

        # Create a future event via API
        payload = future_event_payload("list")
        await client.post(
            "/api/events",
            json=payload,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        response = await client.get(
            "/api/events",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 200
        events = response.json()
        names = [e["name"] for e in events]
        assert "Past Event" not in names
        assert payload["name"] in names


class TestSearchEvents:
    async def test_search_by_name(self, client: AsyncClient, admin_token: str, user_token: str):
        """Search by name returns matching events."""
        payload = future_event_payload()
        payload["name"] = "Unique Rock Show"
        await client.post("/api/events", json=payload, headers={"Authorization": f"Bearer {admin_token}"})

        response = await client.get(
            "/api/events/search?name=Unique+Rock",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 200
        results = response.json()
        assert any("Unique Rock Show" in e["name"] for e in results)

    async def test_search_by_category(self, client: AsyncClient, admin_token: str, user_token: str):
        """Search by category returns only events of that category."""
        payload = future_event_payload()
        payload["category"] = "sports"
        await client.post("/api/events", json=payload, headers={"Authorization": f"Bearer {admin_token}"})

        response = await client.get(
            "/api/events/search?category=sports",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 200
        results = response.json()
        assert all(e["category"] == "sports" for e in results)
        assert len(results) >= 1

    async def test_search_by_price_range(self, client: AsyncClient, admin_token: str, user_token: str):
        """Search by price_min and price_max filters correctly."""
        payload = future_event_payload()
        payload["ticket_price"] = 999.00
        await client.post("/api/events", json=payload, headers={"Authorization": f"Bearer {admin_token}"})

        response = await client.get(
            "/api/events/search?price_min=900&price_max=1100",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 200
        results = response.json()
        assert all(900 <= float(e["ticket_price"]) <= 1100 for e in results)
        assert len(results) >= 1

    async def test_search_by_date_range(self, client: AsyncClient, admin_token: str, user_token: str):
        """Search by date_from and date_to returns events within the range."""
        future_date = datetime.now(timezone.utc) + timedelta(days=60)
        payload = future_event_payload()
        payload["event_datetime"] = future_date.isoformat()
        await client.post("/api/events", json=payload, headers={"Authorization": f"Bearer {admin_token}"})

        date_from = (future_date - timedelta(days=1)).isoformat()
        date_to = (future_date + timedelta(days=1)).isoformat()
        response = await client.get(
            f"/api/events/search?date_from={date_from}&date_to={date_to}",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 200
        results = response.json()
        assert len(results) >= 1


class TestUpdateEvent:
    async def test_admin_can_update_event(
        self, client: AsyncClient, admin_token: str, sample_event: Event
    ):
        """Admin can PUT /api/events/:id and get back updated data."""
        response = await client.put(
            f"/api/events/{sample_event.id}",
            json={"name": "Updated Concert Name"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        assert response.json()["name"] == "Updated Concert Name"

    async def test_duplicate_code_on_update_rejected(
        self, client: AsyncClient, admin_token: str, db_session: AsyncSession
    ):
        """Updating an event's code to one already used by another event returns 409."""
        headers = {"Authorization": f"Bearer {admin_token}"}
        p1 = future_event_payload("upd1")
        p2 = future_event_payload("upd2")
        r1 = await client.post("/api/events", json=p1, headers=headers)
        r2 = await client.post("/api/events", json=p2, headers=headers)
        event2_id = r2.json()["id"]

        response = await client.put(
            f"/api/events/{event2_id}",
            json={"event_code": p1["event_code"]},
            headers=headers,
        )
        assert response.status_code == 409

    async def test_non_admin_cannot_update_event(
        self, client: AsyncClient, user_token: str, sample_event: Event
    ):
        """A regular user attempting PUT /api/events/:id gets 403."""
        response = await client.put(
            f"/api/events/{sample_event.id}",
            json={"name": "Hacked Name"},
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 403


class TestDeleteEvent:
    async def test_admin_can_delete_event(self, client: AsyncClient, admin_token: str):
        """Admin can DELETE /api/events/:id and gets 204 No Content."""
        payload = future_event_payload("del")
        create_resp = await client.post(
            "/api/events",
            json=payload,
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        event_id = create_resp.json()["id"]

        delete_resp = await client.delete(
            f"/api/events/{event_id}",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert delete_resp.status_code == 204

    async def test_non_admin_cannot_delete_event(
        self, client: AsyncClient, user_token: str, sample_event: Event
    ):
        """A regular user attempting DELETE /api/events/:id gets 403."""
        response = await client.delete(
            f"/api/events/{sample_event.id}",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 403
