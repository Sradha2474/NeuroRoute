"""Aggregates all v1 routes."""

from fastapi import APIRouter

from app.api.routes import benchmark, health, history, models, query, upload, workflow
from app.core.constants import API_PREFIX

api_router = APIRouter(prefix=API_PREFIX)
for module in (health, models, query, upload, history, workflow, benchmark):
    api_router.include_router(module.router)
