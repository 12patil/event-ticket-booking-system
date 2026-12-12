# Event Ticket Booking System

A full-stack event ticket booking platform built with **FastAPI**, **PostgreSQL**, **React**, and **Tailwind CSS**, following Test-Driven Development practices.

---

## Features

### Backend
- JWT-based user authentication (register, login, `/me` profile)
- Full event management: create, list, search, update, delete
- Ticket booking with seat decrement and race-condition protection (`SELECT FOR UPDATE`)
- Booking cancellation with seat restoration
- Admin-only operations protected by role-based middleware
- Search events by name, venue, category, date range, and price range
- Admin seed script creates the default admin on first startup
- 38 pytest tests, 78% coverage

### Frontend
- Clean, minimal SaaS-style UI built with React + Tailwind CSS
- Login and registration with auto-login after signup
- Events dashboard with responsive card grid
- Search and filter bar (name, category, price range, date range)
- Booking modal with live total price calculation
- My Bookings page with cancel functionality
- Admin panel: create, edit, delete events and add seats
- Protected routes — unauthenticated users redirected to login

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.10, FastAPI 0.111, SQLAlchemy 2.0 (async) |
| Database | PostgreSQL 18 (port 5433) |
| Migrations | Alembic 1.13 |
| Auth | JWT via python-jose, bcrypt via passlib |
| Testing | pytest 8.2, pytest-asyncio, httpx, pytest-cov |
| Frontend | React 18, TypeScript, Vite 4 |
| Styling | Tailwind CSS v3 |
| HTTP Client | Axios |
| Routing | React Router v6 |

---

## Prerequisites

- Python 3.10+
- Node.js 18+
- PostgreSQL 18 running locally (default user: `postgres`)

---

## Local Setup

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd event-ticket-booking
```

### 2. Create the database

```bash
# Replace port/password as needed
psql -U postgres -h localhost -p 5433 -c "CREATE DATABASE ticket_booking;"
```

### 3. Backend setup

```bash
cd backend

# Create and activate virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Configure environment
copy .env.example .env
# Edit .env — set your DATABASE_URL, SECRET_KEY, and admin credentials

# Run database migrations
alembic upgrade head

# Start the API server
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`.  
Interactive docs: `http://localhost:8000/docs`

**Default admin credentials** (set in `.env`):
- Email: `admin@ticketing.com`
- Password: `Admin@123`

### 4. Frontend setup

```bash
cd frontend

# Install dependencies
npm install

# Start the dev server
npm run dev
```

The frontend will be available at `http://localhost:5173`.

---

## Running Tests

```bash
cd backend

# Activate venv first
venv\Scripts\activate

# Run all tests
pytest tests/ -v

# Run with coverage report
pytest tests/ --cov=app --cov-report=term-missing

# View saved test report
cat test-report.txt
```

### Test Results Summary

```
38 passed in ~80s
Coverage: 78%

test_auth.py     — 7 tests  (register, login, duplicate email, bad credentials)
test_events.py   — 15 tests (CRUD, search, auth guards, business rules)
test_bookings.py — 16 tests (book, cancel, add seats, edge cases)
```

---

## API Endpoints

### Auth
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/api/auth/register` | — | Register new user |
| POST | `/api/auth/login` | — | Login, returns JWT |
| GET | `/api/auth/me` | Bearer | Get current user profile |

### Events
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/api/events` | Admin | Create event |
| GET | `/api/events` | Bearer | List upcoming events |
| GET | `/api/events/search` | Bearer | Search events |
| PUT | `/api/events/:id` | Admin | Update event |
| DELETE | `/api/events/:id` | Admin | Delete event |

### Bookings
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/api/events/:id/book` | Bearer | Book tickets |
| POST | `/api/events/:id/add-seats` | Admin | Add seats |
| GET | `/api/bookings/me` | Bearer | My bookings |
| POST | `/api/bookings/:id/cancel` | Bearer | Cancel booking |

---

## Project Structure

```
event-ticket-booking/
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI app, CORS, lifespan
│   │   ├── database.py       # Async SQLAlchemy engine + session
│   │   ├── seed.py           # Admin user seed on startup
│   │   ├── models/           # SQLAlchemy ORM models
│   │   ├── schemas/          # Pydantic request/response models
│   │   ├── routers/          # FastAPI route handlers
│   │   ├── services/         # Business logic layer
│   │   └── core/             # Config, security, dependencies
│   ├── tests/
│   │   ├── conftest.py       # Fixtures, test DB setup
│   │   ├── test_auth.py
│   │   ├── test_events.py
│   │   └── test_bookings.py
│   ├── alembic/              # Database migrations
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── test-report.txt       # Saved coverage report
│   └── .env.example
├── frontend/
│   └── src/
│       ├── api/client.ts     # Axios instance with JWT interceptor
│       ├── context/          # AuthContext
│       ├── components/       # Navbar, EventCard, BookingModal, etc.
│       └── pages/            # Login, Register, Events, Bookings, Admin
├── prompts/                  # AI chat history (see submission guidelines)
└── README.md
```

---

## Screenshots

### Events Dashboard
Displays all 5 upcoming events in a responsive 3-column card grid. Each card shows the category badge (colour-coded), event name, venue, date/time, price, and available seats. The search bar at the top supports filtering by name/venue, category, price range, and date range.

![Events Dashboard](screenshots/events-dashboard.png)

### My Bookings
Shows the logged-in user's booking history. Each booking displays the event name, venue, date/time, number of tickets, total price, booking date, and a green **Confirmed** status badge. A **Cancel** button appears on bookings where the event has not yet started.

![My Bookings](screenshots/my-bookings.png)

### Booking Modal
Opens when the user clicks **Book Now** on an event card. Shows the event name, venue, date, price per ticket, a ticket quantity input, and a live-calculated total price. The **Confirm Booking** button submits the booking to the API.

![Booking Modal](screenshots/booking-modal.png)

---

## My AI Usage

### Tools Used
- **Kiro AI** (Kiro IDE) — used throughout the entire project

### How I Used AI

| Task | How AI helped |
|---|---|
| **Architecture design** | Discussed and finalised the monorepo structure, DB schema, and API endpoint design |
| **TDD planning** | Helped write the full test plan (all test cases) before writing any implementation |
| **Test files** | Generated initial test scaffolding for `test_auth.py`, `test_events.py`, `test_bookings.py` following the RED-GREEN-REFACTOR pattern |
| **Backend boilerplate** | Generated models, schemas, services, and routers; I reviewed and adjusted business logic (e.g. row locking for race conditions, cancellation rules) |
| **Debugging** | Diagnosed and fixed: `bcrypt 5.x` / passlib incompatibility, `pytest-asyncio` event loop scoping issue, `asyncpg` connection contention during test teardown, ISO datetime `+` encoding in URL query params |
| **Frontend components** | Generated initial structure for all React components and pages; I refined the Tailwind styling and UX flow |
| **README** | Generated this README with my project-specific details filled in |

### Reflection

Using Kiro as an AI pair programmer significantly accelerated the scaffolding and boilerplate phases — work that would normally take 2–3 hours (setting up models, schemas, routers, test fixtures) took under 30 minutes. The more valuable use was in the **debugging phase**: the asyncpg event loop issue and the pytest-asyncio scoping problem are non-trivial to diagnose, and AI helped pinpoint the root cause quickly.

That said, AI did not replace understanding. I had to review every generated piece of code, correct the test isolation strategy (the initial savepoint approach failed and needed rethinking), verify the business rules were correctly encoded (e.g. the `SELECT FOR UPDATE` locking, the cancellation-after-event-starts check), and make deliberate decisions about the architecture.

The key insight: AI is most effective as a **high-speed first-draft generator** that you then read critically, test, and own.

---

## Business Rules Implemented

- **Unique event code**: duplicate codes on create or update are rejected with 409
- **Ticket count validation**: must be ≥ 1 and ≤ seats available; invalid requests return 422/400 and seats are unchanged
- **No past event booking**: events whose datetime has passed cannot be booked (400)
- **Total price at booking time**: stored as `ticket_price × tickets` at the moment of booking
- **Cancellation ownership**: only the user who made the booking can cancel it (403 otherwise)
- **Cancellation timing**: cannot cancel after the event has started (400)
- **No double cancellation**: cancelling an already-cancelled booking returns 400
- **Seat restoration**: cancellation increments `seats_available` back on the event
- **Race condition protection**: seat decrement uses `SELECT FOR UPDATE` row-level locking
