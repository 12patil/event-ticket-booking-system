"""FastAPI application entry point."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import AsyncSessionLocal
from app.routers import auth, events, bookings
from app.seed import seed_admin


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run startup tasks (seed admin) and cleanup on shutdown."""
    async with AsyncSessionLocal() as db:
        await seed_admin(db)
    yield


app = FastAPI(
    title="Event Ticket Booking System",
    description="A RESTful API for booking event tickets with JWT authentication.",
    version="1.0.0",
    lifespan=lifespan,
)

# Allow the React dev server and any deployed frontend origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(events.router)
app.include_router(bookings.router)


@app.get("/", tags=["Health"])
async def root():
    return {"status": "ok", "message": "Event Ticket Booking API is running"}
