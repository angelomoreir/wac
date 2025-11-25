"""
Reports & Analysis API routes - Benchmarks, Comparison, Export, Scheduled Reports
"""
from fastapi import APIRouter
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional
from pathlib import Path
from backend.services.reports_service import ReportsService

router = APIRouter(prefix="/api/reports", tags=["reports"])

REPORTS_DIR = Path(__file__).parent.parent.parent / "database" / "reports"


class SnapshotRequest(BaseModel):
    name: Optional[str] = None


class CompareRequest(BaseModel):
    id1: str
    id2: str


class EmailConfigRequest(BaseModel):
    smtp_server: str
    smtp_port: int
    email: str
    password: str
    recipient: str


class SendReportRequest(BaseModel):
    report_type: str = "system"


# Benchmarks
@router.post("/benchmark/cpu")
async def run_cpu_benchmark():
    return ReportsService.run_cpu_benchmark()


@router.post("/benchmark/ram")
async def run_ram_benchmark():
    return ReportsService.run_ram_benchmark()


@router.post("/benchmark/disk")
async def run_disk_benchmark():
    return ReportsService.run_disk_benchmark()


@router.post("/benchmark/full")
async def run_full_benchmark():
    return ReportsService.run_full_benchmark()


@router.get("/benchmark/history")
async def get_benchmark_history():
    return ReportsService.get_benchmark_history()


# Performance Comparison
@router.post("/snapshot")
async def create_snapshot(request: SnapshotRequest):
    return ReportsService.create_snapshot(request.name)


@router.get("/snapshots")
async def get_snapshots():
    return ReportsService.get_snapshots()


@router.post("/compare")
async def compare_snapshots(request: CompareRequest):
    return ReportsService.compare_snapshots(request.id1, request.id2)


# Export
@router.post("/export/performance")
async def export_performance():
    return ReportsService.export_performance_history()


@router.post("/export/benchmarks")
async def export_benchmarks():
    return ReportsService.export_benchmarks()


@router.post("/export/system")
async def export_system_report():
    return ReportsService.export_system_report()


@router.get("/exports")
async def get_exports():
    return ReportsService.get_exports()


@router.get("/download/{filename}")
async def download_export(filename: str):
    filepath = REPORTS_DIR / filename
    if filepath.exists():
        return FileResponse(filepath, filename=filename)
    return {"error": "Ficheiro não encontrado"}


# Email Reports
@router.get("/email/config")
async def get_email_config():
    return ReportsService.get_email_config()


@router.post("/email/config")
async def save_email_config(request: EmailConfigRequest):
    return ReportsService.save_email_config(
        request.smtp_server, request.smtp_port, 
        request.email, request.password, request.recipient
    )


@router.post("/email/test")
async def test_email():
    return ReportsService.test_email()


@router.post("/email/send")
async def send_report_email(request: SendReportRequest):
    return ReportsService.send_report_email(request.report_type)
