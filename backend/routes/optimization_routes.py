"""
Optimization API routes
"""
from fastapi import APIRouter, Query
from pydantic import BaseModel
from backend.services.optimization_service import OptimizationService

router = APIRouter(prefix="/api/optimization", tags=["optimization"])


class PagefileRequest(BaseModel):
    drive: str
    initial_mb: int
    max_mb: int


class TweakRequest(BaseModel):
    tweak_id: str
    enable: bool


@router.get("/drives")
async def get_drives():
    """Get drives info (HDD/SSD)"""
    return OptimizationService.get_drives_info()


@router.get("/drives/{drive_letter}/analyze")
async def analyze_drive(drive_letter: str):
    """Analyze drive fragmentation"""
    return OptimizationService.analyze_drive(drive_letter.upper())


@router.post("/drives/{drive_letter}/defrag")
async def defrag_drive(drive_letter: str, optimize: bool = False):
    """Defragment a drive"""
    return OptimizationService.defrag_drive(drive_letter.upper(), optimize)


@router.post("/drives/{drive_letter}/trim")
async def run_trim(drive_letter: str):
    """Run TRIM on SSD"""
    return OptimizationService.run_trim(drive_letter.upper())


@router.get("/pagefile")
async def get_pagefile():
    """Get pagefile settings"""
    return OptimizationService.get_pagefile_settings()


@router.post("/pagefile")
async def set_pagefile(request: PagefileRequest):
    """Set pagefile size"""
    return OptimizationService.set_pagefile(request.drive, request.initial_mb, request.max_mb)


@router.get("/tweaks")
async def get_tweaks():
    """Get performance tweaks"""
    return OptimizationService.get_performance_tweaks()


@router.post("/tweaks/apply")
async def apply_tweak(request: TweakRequest):
    """Apply a performance tweak"""
    return OptimizationService.apply_tweak(request.tweak_id, request.enable)


@router.post("/disk-cleanup")
async def disk_cleanup(drive: str = "C"):
    """Run disk cleanup"""
    return OptimizationService.run_disk_cleanup(drive)


@router.post("/clear-memory")
async def clear_memory():
    """Clear standby memory"""
    return OptimizationService.clear_memory()
