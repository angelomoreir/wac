"""
Monitoring API routes - Performance History, Alerts, Reports, Dashboard
"""
from fastapi import APIRouter, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import List, Dict, Any
from backend.services.monitoring_service import MonitoringService

router = APIRouter(prefix="/api/monitoring", tags=["monitoring"])


class ThresholdRequest(BaseModel):
    key: str
    value: int


class WidgetToggleRequest(BaseModel):
    widget_id: str
    enabled: bool


class WidgetsRequest(BaseModel):
    widgets: List[Dict[str, Any]]


# ============== PERFORMANCE HISTORY ==============

@router.get("/history")
async def get_performance_history(hours: int = Query(1, ge=1, le=24)):
    """Get performance history for specified hours"""
    return MonitoringService.get_performance_history(hours)


@router.post("/record")
async def record_performance():
    """Record current performance snapshot"""
    return MonitoringService.record_current_performance()


@router.get("/live")
async def get_live_stats():
    """Get live stats for dashboard"""
    return MonitoringService.get_live_stats()


# ============== ALERTS ==============

@router.get("/alerts")
async def get_alerts(unread_only: bool = False):
    """Get all alerts"""
    return MonitoringService.get_alerts(unread_only)


@router.post("/alerts/read")
async def mark_alerts_read():
    """Mark all alerts as read"""
    return MonitoringService.mark_alerts_read()


@router.delete("/alerts")
async def clear_alerts():
    """Clear all alerts"""
    return MonitoringService.clear_alerts()


@router.get("/thresholds")
async def get_thresholds():
    """Get alert thresholds"""
    return MonitoringService.get_alert_thresholds()


@router.post("/thresholds")
async def set_threshold(request: ThresholdRequest):
    """Set an alert threshold"""
    return MonitoringService.set_alert_threshold(request.key, request.value)


# ============== REPORTS ==============

@router.get("/report")
async def generate_report():
    """Generate system report data"""
    return MonitoringService.generate_system_report()


@router.get("/report/html", response_class=HTMLResponse)
async def get_report_html():
    """Get HTML report (can be printed/saved as PDF)"""
    report_data = MonitoringService.generate_system_report()
    if report_data.get("success"):
        return MonitoringService.export_report_html(report_data["report"])
    return "<html><body><h1>Error generating report</h1></body></html>"


# ============== DASHBOARD WIDGETS ==============

@router.get("/widgets")
async def get_widgets():
    """Get dashboard widget configuration"""
    return MonitoringService.get_dashboard_widgets()


@router.post("/widgets")
async def save_widgets(request: WidgetsRequest):
    """Save dashboard widget configuration"""
    return MonitoringService.save_dashboard_widgets(request.widgets)


@router.post("/widgets/toggle")
async def toggle_widget(request: WidgetToggleRequest):
    """Toggle a specific widget"""
    return MonitoringService.toggle_widget(request.widget_id, request.enabled)
