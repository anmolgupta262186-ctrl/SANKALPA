"""Shared ORM base primitives (import app.models.registry for Alembic metadata registration)."""

from app.models.base import Base, UTCDateTime

__all__ = ["Base", "UTCDateTime"]
