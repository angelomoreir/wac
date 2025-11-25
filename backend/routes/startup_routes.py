"""
Startup Manager API routes
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from backend.services.startup_service import StartupService

router = APIRouter(prefix="/api/startup", tags=["Startup"])


class ToggleRequest(BaseModel):
    name: str
    location: str
    enable: bool


class AddStartupRequest(BaseModel):
    name: str
    path: str
    current_user: bool = True


class RemoveStartupRequest(BaseModel):
    name: str
    location: str


@router.get("/list")
async def list_startup_programs():
    """List all startup programs"""
    try:
        return StartupService.list_startup_programs()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/toggle")
async def toggle_startup(request: ToggleRequest):
    """Enable or disable a startup program"""
    try:
        result = StartupService.toggle_startup_program(
            request.name, request.location, request.enable
        )
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("message"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/add")
async def add_startup(request: AddStartupRequest):
    """Add a new startup program"""
    try:
        result = StartupService.add_startup_program(
            request.name, request.path, request.current_user
        )
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("message"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/remove")
async def remove_startup(request: RemoveStartupRequest):
    """Remove a startup program"""
    try:
        result = StartupService.remove_startup_program(request.name, request.location)
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("message"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/backup")
async def backup_startup(backup_name: Optional[str] = None):
    """Backup all startup entries"""
    try:
        return StartupService.backup_startup_entries(backup_name)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/backups")
async def get_backups():
    """Get list of startup backups"""
    try:
        return StartupService.get_backups()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
