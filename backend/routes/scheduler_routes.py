"""
Task Scheduler API routes
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from backend.services.scheduler_service import SchedulerService

router = APIRouter(prefix="/api/scheduler", tags=["Scheduler"])


class CreateTaskRequest(BaseModel):
    name: str
    schedule: str  # daily, weekly, monthly
    cleanup_types: List[str]  # temp, browser, recycle


class TaskNameRequest(BaseModel):
    task_name: str


class EnableTaskRequest(BaseModel):
    task_name: str
    enabled: bool


@router.get("/tasks")
async def list_tasks():
    """List all scheduled tasks"""
    try:
        return SchedulerService.list_tasks()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tasks/create")
async def create_task(request: CreateTaskRequest):
    """Create a new scheduled cleanup task"""
    try:
        result = SchedulerService.create_cleanup_task(
            request.name, request.schedule, request.cleanup_types
        )
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("message"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/tasks/{task_name}")
async def delete_task(task_name: str):
    """Delete a scheduled task"""
    try:
        result = SchedulerService.delete_task(task_name)
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("message"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tasks/enable")
async def enable_task(request: EnableTaskRequest):
    """Enable or disable a task"""
    try:
        result = SchedulerService.enable_task(request.task_name, request.enabled)
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("message"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tasks/run")
async def run_task(request: TaskNameRequest):
    """Run a task immediately"""
    try:
        result = SchedulerService.run_task_now(request.task_name)
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("message"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tasks/{task_name}/history")
async def get_task_history(task_name: str):
    """Get task execution history"""
    try:
        return SchedulerService.get_task_history(task_name)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
