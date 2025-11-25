"""
Hardware API routes
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.services.hardware_service import HardwareService

router = APIRouter(prefix="/api/hardware", tags=["hardware"])


class PowerPlanRequest(BaseModel):
    guid: str


class HibernateRequest(BaseModel):
    enable: bool


@router.get("/temperatures")
async def get_temperatures():
    """Get system temperatures"""
    return HardwareService.get_temperatures()


@router.get("/power/plans")
async def get_power_plans():
    """Get available power plans"""
    return HardwareService.get_power_plans()


@router.post("/power/plans/set")
async def set_power_plan(request: PowerPlanRequest):
    """Set active power plan"""
    return HardwareService.set_power_plan(request.guid)


@router.get("/power/settings")
async def get_power_settings():
    """Get power settings"""
    return HardwareService.get_power_settings()


@router.post("/power/hibernate")
async def toggle_hibernate(request: HibernateRequest):
    """Enable or disable hibernation"""
    return HardwareService.toggle_hibernate(request.enable)


@router.get("/info")
async def get_hardware_info():
    """Get detailed hardware information"""
    return HardwareService.get_detailed_hardware()


@router.post("/benchmark")
async def run_benchmark():
    """Run system benchmark"""
    return HardwareService.run_benchmark()
