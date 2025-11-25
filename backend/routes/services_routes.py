"""
Windows Services Manager API routes
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from backend.services.services_service import ServicesService

router = APIRouter(prefix="/api/services", tags=["Services"])


class ServiceControlRequest(BaseModel):
    name: str


class ServiceStartupTypeRequest(BaseModel):
    name: str
    startup_type: str


@router.get("/list")
async def list_services():
    """List all Windows services"""
    try:
        result = ServicesService.list_services()
        if "error" in result:
            raise HTTPException(status_code=500, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/search")
async def search_services(query: str = Query(..., min_length=1)):
    """Search services by name"""
    try:
        return ServicesService.search_services(query)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/critical")
async def get_critical_services():
    """Get status of critical Windows services"""
    try:
        return ServicesService.get_critical_services_status()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{service_name}")
async def get_service_info(service_name: str):
    """Get detailed info about a service"""
    try:
        result = ServicesService.get_service_info(service_name)
        if not result.get("success"):
            raise HTTPException(status_code=404, detail=result.get("error"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/start")
async def start_service(request: ServiceControlRequest):
    """Start a Windows service"""
    try:
        result = ServicesService.start_service(request.name)
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("message"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stop")
async def stop_service(request: ServiceControlRequest):
    """Stop a Windows service"""
    try:
        result = ServicesService.stop_service(request.name)
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("message"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/restart")
async def restart_service(request: ServiceControlRequest):
    """Restart a Windows service"""
    try:
        result = ServicesService.restart_service(request.name)
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("message"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/startup-type")
async def set_startup_type(request: ServiceStartupTypeRequest):
    """Set service startup type"""
    try:
        result = ServicesService.set_service_startup_type(
            request.name, request.startup_type
        )
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("message"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
