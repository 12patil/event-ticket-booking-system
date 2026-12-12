"""Import all models so Alembic autodiscovers them for migrations."""
from app.models.user import User
from app.models.event import Event
from app.models.booking import Booking

__all__ = ["User", "Event", "Booking"]
