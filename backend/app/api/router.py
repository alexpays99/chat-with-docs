"""Top-level API router.

Aggregates feature routers into one object that the app factory includes. New routers
(upload, documents, chat) are registered here as later milestones add them.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.routes import chat, documents, health, search

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(documents.router)
api_router.include_router(search.router)
api_router.include_router(chat.router)
