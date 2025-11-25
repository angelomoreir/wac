"""
System cleaner API routes
"""
from fastapi import APIRouter, HTTPException, Query
from backend.services.cleaner_service import CleanerService
from backend.database import get_cleanup_history

router = APIRouter(prefix="/api/cleaner", tags=["Cleaner"])


@router.get("/scan")
async def scan_all():
    """Scan all cleanable areas"""
    try:
        return CleanerService.scan_all()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/scan/temp")
async def scan_temp():
    """Scan temporary files"""
    try:
        return CleanerService.scan_temp_files()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/scan/browser")
async def scan_browser(browser: str = Query("all")):
    """Scan browser cache"""
    try:
        return CleanerService.scan_browser_cache(browser)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/clean")
async def clean_all():
    """Clean all areas"""
    try:
        return CleanerService.clean_all()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/clean/temp")
async def clean_temp():
    """Clean temporary files"""
    try:
        return CleanerService.clean_temp_files()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/clean/recycle")
async def clean_recycle():
    """Empty recycle bin"""
    try:
        return CleanerService.empty_recycle_bin()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/clean/browser")
async def clean_browser(browser: str = Query("all")):
    """Clean browser cache"""
    try:
        return CleanerService.clean_browser_cache(browser)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history")
async def get_history(limit: int = Query(50, ge=1, le=200)):
    """Get cleanup history"""
    try:
        return {"history": get_cleanup_history(limit)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
