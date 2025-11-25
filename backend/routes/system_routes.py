"""
System information API routes
"""
from fastapi import APIRouter, HTTPException, Query
from backend.services.system_service import SystemService
from backend.database import get_logs, get_system_snapshots

router = APIRouter(prefix="/api/system", tags=["System"])


@router.get("/info")
async def get_system_info():
    """Get general system information"""
    try:
        return SystemService.get_system_info()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/cpu")
async def get_cpu_info():
    """Get CPU information and usage"""
    try:
        return SystemService.get_cpu_info()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/memory")
async def get_memory_info():
    """Get memory information and usage"""
    try:
        return SystemService.get_memory_info()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/disks")
async def get_disk_info():
    """Get disk information"""
    try:
        return {"disks": SystemService.get_disk_info()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/network")
async def get_network_info():
    """Get network information"""
    try:
        return SystemService.get_network_info()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/processes")
async def get_processes(
    sort_by: str = Query("memory", regex="^(cpu|memory|name)$"),
    limit: int = Query(20, ge=1, le=100)
):
    """Get top processes"""
    try:
        return {"processes": SystemService.get_processes_info(sort_by, limit)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/dashboard")
async def get_dashboard():
    """Get full dashboard data"""
    try:
        return SystemService.get_full_dashboard()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/process/{pid}/kill")
async def kill_process(pid: int):
    """Kill a process by PID"""
    try:
        result = SystemService.kill_process(pid)
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("message"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/logs")
async def get_system_logs(
    limit: int = Query(100, ge=1, le=500),
    category: str = None,
    level: str = None
):
    """Get system logs from database"""
    try:
        return {"logs": get_logs(limit, category, level)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/snapshots")
async def get_snapshots(limit: int = Query(60, ge=1, le=200)):
    """Get system snapshots for charts"""
    try:
        return {"snapshots": get_system_snapshots(limit)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
