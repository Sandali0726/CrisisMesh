from fastapi import APIRouter
from . import reports, processing, incidents, assessments, resources, allocations, dashboard, assignments, simulations, admin

api_router = APIRouter()
api_router.include_router(reports.router)
api_router.include_router(processing.router)
api_router.include_router(incidents.router)
api_router.include_router(assessments.router)
api_router.include_router(resources.router)
api_router.include_router(allocations.router)
api_router.include_router(dashboard.router)
api_router.include_router(assignments.router)
api_router.include_router(simulations.router)
api_router.include_router(admin.router)
