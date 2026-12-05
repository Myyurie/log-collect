# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""v1 router aggregation: register new sub-routers here."""

from fastapi import APIRouter

from web_api.api.v1 import (
    admin_logs,
    admins,
    ai,
    auth,
    classifications,
    docker,
    llm_providers,
    log_analysis,
    log_records,
    notifications,
    overview,
    projects,
    system,
)

router = APIRouter()
router.include_router(auth.router)
router.include_router(admins.router)
router.include_router(admin_logs.router)
router.include_router(overview.router)
router.include_router(projects.router)
router.include_router(classifications.router)
router.include_router(log_records.router)
router.include_router(log_analysis.router)
router.include_router(notifications.channels_router)
router.include_router(notifications.configs_router)
router.include_router(llm_providers.router)
router.include_router(ai.router)
router.include_router(docker.router)
router.include_router(system.router)
