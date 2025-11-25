"""
Automation API routes - Cleaning Profiles, Backups, System Restore
"""
from fastapi import APIRouter
from pydantic import BaseModel
from typing import Dict, Any, Optional, List
from backend.services.automation_service import AutomationService

router = APIRouter(prefix="/api/automation", tags=["automation"])


class ProfileRequest(BaseModel):
    id: str
    name: str
    description: str
    icon: str = "settings"
    color: str = "gray"
    actions: Dict[str, Any]


class BackupRequest(BaseModel):
    name: Optional[str] = None


class RestorePointRequest(BaseModel):
    description: str = "QCS Manual Restore Point"


class RestoreRequest(BaseModel):
    restore_point_id: int


# ============== CLEANING PROFILES ==============

@router.get("/profiles")
async def get_profiles():
    """Get all cleaning profiles"""
    return AutomationService.get_profiles()


@router.post("/profiles")
async def save_profile(profile: ProfileRequest):
    """Save a custom profile"""
    return AutomationService.save_profile(profile.dict())


@router.delete("/profiles/{profile_id}")
async def delete_profile(profile_id: str):
    """Delete a custom profile"""
    return AutomationService.delete_profile(profile_id)


@router.post("/profiles/{profile_id}/apply")
async def apply_profile(profile_id: str):
    """Apply a cleaning profile"""
    return AutomationService.apply_profile(profile_id)


# ============== CONFIG BACKUP ==============

@router.get("/backups")
async def get_backups():
    """Get list of backups"""
    return AutomationService.get_backups()


@router.post("/backups")
async def create_backup(request: BackupRequest):
    """Create a new backup"""
    return AutomationService.create_backup(request.name)


@router.post("/backups/{filename}/restore")
async def restore_backup(filename: str):
    """Restore from a backup"""
    return AutomationService.restore_backup(filename)


@router.delete("/backups/{filename}")
async def delete_backup(filename: str):
    """Delete a backup"""
    return AutomationService.delete_backup(filename)


# ============== SYSTEM RESTORE ==============

@router.get("/restore-points")
async def get_restore_points():
    """Get available system restore points"""
    return AutomationService.get_restore_points()


@router.post("/restore-points")
async def create_restore_point(request: RestorePointRequest):
    """Create a new system restore point"""
    return AutomationService.create_restore_point(request.description)


@router.get("/restore-settings")
async def get_restore_settings():
    """Get system restore settings"""
    return AutomationService.get_restore_settings()


@router.post("/restore")
async def initiate_restore(request: RestoreRequest):
    """Initiate system restore"""
    return AutomationService.initiate_restore(request.restore_point_id)


@router.get("/restore-space")
async def get_restore_space():
    """Get disk space used by system restore"""
    return AutomationService.get_disk_space_used_by_restore()
