"""
Advanced Cleaner API routes
"""
from fastapi import APIRouter, Query
from pydantic import BaseModel
from typing import List
from backend.services.advanced_cleaner_service import AdvancedCleanerService

router = APIRouter(prefix="/api/cleaner/advanced", tags=["advanced-cleaner"])


class DeleteFilesRequest(BaseModel):
    files: List[str]


class UninstallRequest(BaseModel):
    uninstall_string: str
    silent: bool = False


class ResidueRequest(BaseModel):
    program_name: str
    install_location: str = ""


class CleanResidueRequest(BaseModel):
    folders: List[str]


@router.get("/duplicates/scan")
async def scan_duplicates(
    path: str = Query(..., description="Path to scan"),
    min_size: int = Query(1024, description="Minimum file size in bytes")
):
    """Scan for duplicate files"""
    return AdvancedCleanerService.scan_duplicates(path, min_size)


@router.post("/duplicates/delete")
async def delete_duplicates(request: DeleteFilesRequest):
    """Delete duplicate files"""
    return AdvancedCleanerService.delete_duplicates(request.files)


@router.get("/large-files/scan")
async def scan_large_files(
    path: str = Query(..., description="Path to scan"),
    min_size_mb: int = Query(100, description="Minimum file size in MB"),
    limit: int = Query(100, description="Maximum number of results")
):
    """Find large files"""
    return AdvancedCleanerService.scan_large_files(path, min_size_mb, limit)


@router.get("/logs/scan")
async def scan_windows_logs(
    max_age_days: int = Query(30, description="Maximum age in days")
):
    """Scan for old Windows log files"""
    return AdvancedCleanerService.scan_windows_logs(max_age_days)


@router.post("/logs/clean")
async def clean_windows_logs(request: DeleteFilesRequest):
    """Delete old log files"""
    return AdvancedCleanerService.clean_windows_logs(request.files)


@router.get("/programs")
async def get_installed_programs():
    """Get list of installed programs"""
    return AdvancedCleanerService.get_installed_programs()


@router.post("/programs/uninstall")
async def uninstall_program(request: UninstallRequest):
    """Uninstall a program"""
    return AdvancedCleanerService.uninstall_program(request.uninstall_string, request.silent)


@router.post("/programs/residue/scan")
async def find_program_residue(request: ResidueRequest):
    """Find leftover files after uninstall"""
    return AdvancedCleanerService.find_program_residue(request.program_name, request.install_location)


@router.post("/programs/residue/clean")
async def clean_residue(request: CleanResidueRequest):
    """Delete residue folders"""
    return AdvancedCleanerService.clean_residue(request.folders)
