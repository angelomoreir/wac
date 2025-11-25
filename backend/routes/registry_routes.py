"""
Registry Tools API routes
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from backend.services.registry_service import RegistryService

router = APIRouter(prefix="/api/registry", tags=["Registry"])


class ExportRequest(BaseModel):
    key_path: Optional[str] = None
    backup_name: Optional[str] = None


class ImportRequest(BaseModel):
    file_path: str


@router.post("/export")
async def export_registry(request: ExportRequest):
    """Export registry key or full registry"""
    try:
        result = RegistryService.export_registry(request.key_path, request.backup_name)
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("message"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/import")
async def import_registry(request: ImportRequest):
    """Import a registry file"""
    try:
        result = RegistryService.import_registry(request.file_path)
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("message"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/backups")
async def list_backups():
    """List all registry backups"""
    try:
        return RegistryService.list_backups()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/backups/{backup_name}")
async def delete_backup(backup_name: str):
    """Delete a registry backup"""
    try:
        result = RegistryService.delete_backup(backup_name)
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("message"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/scan")
async def scan_invalid_keys():
    """Scan for invalid registry keys"""
    try:
        return RegistryService.scan_invalid_keys()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/clean")
async def clean_invalid_keys(dry_run: bool = Query(True)):
    """Clean invalid registry keys"""
    try:
        result = RegistryService.clean_invalid_keys(dry_run)
        if not result.get("success") and not result.get("dry_run"):
            raise HTTPException(status_code=400, detail=result.get("message"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
