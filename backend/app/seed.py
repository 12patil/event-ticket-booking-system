"""Admin seed: creates the default admin user on application startup if not present."""
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import hash_password
from app.models.user import User


async def seed_admin(db: AsyncSession) -> None:
    """Create the admin user from environment variables if they don't already exist."""
    result = await db.execute(select(User).where(User.email == settings.ADMIN_EMAIL))
    existing = result.scalar_one_or_none()

    if not existing:
        admin = User(
            id=str(uuid.uuid4()),
            email=settings.ADMIN_EMAIL,
            full_name=settings.ADMIN_NAME,
            hashed_password=hash_password(settings.ADMIN_PASSWORD),
            is_admin=True,
        )
        db.add(admin)
        await db.commit()
        print(f"[seed] Admin user created: {settings.ADMIN_EMAIL}")
    else:
        print(f"[seed] Admin user already exists: {settings.ADMIN_EMAIL}")
