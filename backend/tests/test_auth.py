"""
TDD — Auth endpoint tests.
Written BEFORE implementing the endpoints (RED phase).
"""
import pytest
from httpx import AsyncClient


pytestmark = pytest.mark.asyncio


class TestRegister:
    async def test_register_success(self, client: AsyncClient):
        """POST /api/auth/register with valid data returns 201 and the user's email."""
        response = await client.post(
            "/api/auth/register",
            json={
                "full_name": "Alice Smith",
                "email": "alice@example.com",
                "password": "securepassword",
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "alice@example.com"
        assert data["full_name"] == "Alice Smith"
        assert data["is_admin"] is False
        assert "id" in data
        # Password must never be returned
        assert "password" not in data
        assert "hashed_password" not in data

    async def test_register_duplicate_email_returns_409(self, client: AsyncClient):
        """Registering the same email twice returns HTTP 409 Conflict."""
        payload = {
            "full_name": "Bob Jones",
            "email": "bob@example.com",
            "password": "password123",
        }
        first = await client.post("/api/auth/register", json=payload)
        assert first.status_code == 201

        second = await client.post("/api/auth/register", json=payload)
        assert second.status_code == 409
        assert "already exists" in second.json()["detail"].lower()

    async def test_register_missing_fields_returns_422(self, client: AsyncClient):
        """Submitting an incomplete registration payload returns 422 Unprocessable Entity."""
        response = await client.post(
            "/api/auth/register",
            json={"email": "incomplete@example.com"},
        )
        assert response.status_code == 422

    async def test_register_invalid_email_returns_422(self, client: AsyncClient):
        """An invalid email address is rejected with 422."""
        response = await client.post(
            "/api/auth/register",
            json={"full_name": "Charlie", "email": "not-an-email", "password": "pass"},
        )
        assert response.status_code == 422


class TestLogin:
    async def test_login_success_returns_token(self, client: AsyncClient):
        """Logging in with correct credentials returns 200 and an access_token."""
        # Register first
        await client.post(
            "/api/auth/register",
            json={
                "full_name": "Dave Lee",
                "email": "dave@example.com",
                "password": "mypassword",
            },
        )
        # Then login
        response = await client.post(
            "/api/auth/login",
            json={"email": "dave@example.com", "password": "mypassword"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert len(data["access_token"]) > 20

    async def test_login_wrong_password_returns_401(self, client: AsyncClient):
        """Login with an incorrect password returns HTTP 401 Unauthorized."""
        await client.post(
            "/api/auth/register",
            json={"full_name": "Eve", "email": "eve@example.com", "password": "correct"},
        )
        response = await client.post(
            "/api/auth/login",
            json={"email": "eve@example.com", "password": "wrong"},
        )
        assert response.status_code == 401

    async def test_login_unknown_email_returns_401(self, client: AsyncClient):
        """Login with an email that was never registered returns HTTP 401."""
        response = await client.post(
            "/api/auth/login",
            json={"email": "ghost@example.com", "password": "doesntmatter"},
        )
        assert response.status_code == 401
