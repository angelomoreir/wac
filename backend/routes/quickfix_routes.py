"""
Quick Fix API routes
"""
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional
import json
from backend.services.quickfix_service import QuickFixService

router = APIRouter(prefix="/api/quickfix", tags=["QuickFix"])


class RestorePointRequest(BaseModel):
    description: Optional[str] = None


@router.post("/dns/flush")
async def flush_dns():
    """Flush DNS cache"""
    try:
        result = QuickFixService.flush_dns()
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("message"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/network/reset")
async def reset_network():
    """Reset network configuration"""
    try:
        return QuickFixService.reset_network()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/network/restart-services")
async def restart_network_services():
    """Restart network services"""
    try:
        return QuickFixService.restart_network_services()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/windows-update/clear-cache")
async def clear_windows_update_cache():
    """Clear Windows Update cache"""
    try:
        return QuickFixService.clear_windows_update_cache()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sfc/scan")
async def run_sfc_scan():
    """Run SFC scan (streaming response)"""
    def generate():
        for update in QuickFixService.run_sfc_scan():
            yield f"data: {json.dumps(update)}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    )


@router.get("/dism/repair")
async def run_dism_repair():
    """Run DISM repair (streaming response)"""
    def generate():
        for update in QuickFixService.run_dism_repair():
            yield f"data: {json.dumps(update)}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    )


@router.post("/chkdsk")
async def run_chkdsk(drive: str = Query("C:"), fix: bool = Query(False)):
    """Run or schedule disk check"""
    try:
        return QuickFixService.run_chkdsk(drive, fix)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/icon-cache/clear")
async def clear_icon_cache():
    """Clear icon and thumbnail cache"""
    try:
        return QuickFixService.clear_icon_cache()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/restore-point/create")
async def create_restore_point(request: RestorePointRequest):
    """Create a system restore point"""
    try:
        result = QuickFixService.create_restore_point(request.description)
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("message"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/restore-point/list")
async def list_restore_points():
    """List system restore points"""
    try:
        return QuickFixService.list_restore_points()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
