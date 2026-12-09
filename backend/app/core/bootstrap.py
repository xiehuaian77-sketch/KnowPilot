"""Create the initial administrator from environment variables.

``ADMIN_EMAIL`` and ``ADMIN_PASSWORD`` are never hardcoded. If either is
missing, seeding is skipped and a warning is logged.
"""

import asyncio
import logging

from app.core.config import settings
from app.db.session import async_session_maker
from app.repositories.user import get_by_email
from app.schemas.user import UserCreate, UserRole
from app.services.user import UserService

logger = logging.getLogger(__name__)

# Values that must not be treated as a real secret. Seeding still proceeds so
# a local checkout can log in, but the process logs a loud warning.
PLACEHOLDER_PASSWORDS = frozenset(
    {
        "admin123",
        "changeme",
        "change-me",
        "password",
        "password123",
        "replace-this-password",
        "change-me-admin-password",
    }
)


async def ensure_admin() -> None:
    """Create or promote the admin described by the environment."""
    email = (settings.ADMIN_EMAIL or "").strip().lower()
    password = settings.ADMIN_PASSWORD or ""
    if not email or not password:
        logger.warning(
            "ADMIN_EMAIL / ADMIN_PASSWORD are not set. No admin user was created. "
            "Copy backend/.env.example to backend/.env, set both values, and restart."
        )
        return
    if password in PLACEHOLDER_PASSWORDS or len(password) < 8:
        logger.warning(
            "ADMIN_PASSWORD is a placeholder or shorter than 8 characters. "
            "Change it before this instance is reachable by anyone else."
        )

    async with async_session_maker() as session:
        existing = await get_by_email(session, email)
        if existing is not None:
            changed = False
            if existing.role != UserRole.ADMIN.value:
                existing.role = UserRole.ADMIN.value
                changed = True
            if not existing.is_app_admin:
                existing.is_app_admin = True
                changed = True
            if changed:
                session.add(existing)
                await session.commit()
                logger.info("Promoted existing user %s to app admin", email)
            else:
                logger.info("Admin user %s already exists", email)
            return

        service = UserService(session)
        user = await service.register(
            UserCreate(
                email=email,
                password=password,
                role=UserRole.ADMIN,
                full_name="KnowPilot Admin",
            )
        )
        user.role = UserRole.ADMIN.value
        user.is_app_admin = True
        session.add(user)
        await session.commit()
        logger.info("Created admin user %s from ADMIN_EMAIL", email)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    asyncio.run(ensure_admin())


if __name__ == "__main__":
    main()
