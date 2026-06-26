"""SQLAlchemy declarative base.

All ORM models (added in Milestone 1) inherit from :class:`Base`, and Alembic reads
``Base.metadata`` for autogeneration. Kept in its own module to avoid import cycles
between models, the engine, and the migration environment.
"""

from __future__ import annotations

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Declarative base shared by every ORM model and by Alembic's target metadata."""
