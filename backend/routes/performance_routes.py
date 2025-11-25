"""
Advanced Performance API routes - Drivers, Overclock Monitor, RAM Cleaner, CPU Affinity
"""
from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional
from backend.services.performance_service import PerformanceService

router = APIRouter(prefix="/api/performance", tags=["performance"])


class BackupRequest(BaseModel):
    name: Optional[str] = None


class RestoreDriverRequest(BaseModel):
    backup_name: str
    inf_file: Optional[str] = None


class AffinityRequest(BaseModel):
    pid: int
    cpus: List[int]


class PriorityRequest(BaseModel):
    pid: int
    priority: str


# ============== DRIVER MANAGER ==============

@router.get("/drivers")
async def get_drivers():
    """Get installed drivers"""
    return PerformanceService.get_installed_drivers()


@router.get("/drivers/updates")
async def check_driver_updates():
    """Check for driver updates"""
    return PerformanceService.check_driver_updates()


@router.post("/drivers/backup")
async def backup_drivers(request: BackupRequest):
    """Backup all drivers"""
    return PerformanceService.backup_drivers(request.name)


@router.get("/drivers/backups")
async def get_driver_backups():
    """Get list of driver backups"""
    return PerformanceService.get_driver_backups()


@router.post("/drivers/restore")
async def restore_driver(request: RestoreDriverRequest):
    """Restore drivers from backup"""
    return PerformanceService.restore_driver(request.backup_name, request.inf_file)


# ============== OVERCLOCK MONITOR ==============

@router.get("/gpu")
async def get_gpu_info():
    """Get GPU information and temperatures"""
    return PerformanceService.get_gpu_info()


@router.get("/cpu/details")
async def get_cpu_details():
    """Get detailed CPU information"""
    return PerformanceService.get_cpu_details()


@router.get("/temperatures")
async def get_temperatures():
    """Get all system temperatures"""
    return PerformanceService.get_system_temperatures()


# ============== RAM CLEANER ==============

@router.get("/memory/details")
async def get_memory_details():
    """Get detailed memory information"""
    return PerformanceService.get_memory_details()


@router.post("/memory/clear-standby")
async def clear_standby_list():
    """Clear Windows Standby List"""
    return PerformanceService.clear_standby_list()


@router.post("/memory/empty-working-sets")
async def empty_working_sets():
    """Empty working sets for all processes"""
    return PerformanceService.empty_working_sets()


@router.post("/memory/flush-cache")
async def flush_system_cache():
    """Flush file system cache"""
    return PerformanceService.flush_system_cache()


@router.post("/memory/optimize")
async def optimize_memory():
    """Run all memory optimization tasks"""
    return PerformanceService.optimize_memory()


# ============== CPU AFFINITY ==============

@router.get("/affinity/processes")
async def get_processes_with_affinity():
    """Get processes with CPU affinity"""
    return PerformanceService.get_processes_with_affinity()


@router.post("/affinity/set")
async def set_cpu_affinity(request: AffinityRequest):
    """Set CPU affinity for a process"""
    return PerformanceService.set_cpu_affinity(request.pid, request.cpus)


@router.post("/priority/set")
async def set_process_priority(request: PriorityRequest):
    """Set process priority"""
    return PerformanceService.set_process_priority(request.pid, request.priority)


@router.get("/affinity/presets")
async def get_affinity_presets():
    """Get common affinity presets"""
    return PerformanceService.get_affinity_presets()
