"""
Security API routes - Windows Updates, Defender, Firewall, Privacy
"""
from fastapi import APIRouter, Query
from pydantic import BaseModel
from backend.services.security_service import SecurityService

router = APIRouter(prefix="/api/security", tags=["security"])


class FirewallProfileRequest(BaseModel):
    profile: str
    enabled: bool


class FirewallRuleRequest(BaseModel):
    rule_name: str
    enabled: bool


class PrivacySettingRequest(BaseModel):
    setting_id: str
    disable: bool


class ScanPathRequest(BaseModel):
    path: str


class PrivacyPresetRequest(BaseModel):
    preset: str


# ============== WINDOWS UPDATES ==============

@router.get("/updates/check")
async def check_updates():
    """Check for Windows updates"""
    return SecurityService.check_windows_updates()


@router.get("/updates/history")
async def get_update_history():
    """Get Windows update history"""
    return SecurityService.get_update_history()


@router.post("/updates/trigger")
async def trigger_update_check():
    """Trigger Windows Update detection"""
    return SecurityService.trigger_update_check()


# ============== WINDOWS DEFENDER ==============

@router.get("/defender/status")
async def get_defender_status():
    """Get Windows Defender status"""
    return SecurityService.get_defender_status()


@router.post("/defender/scan/quick")
async def start_quick_scan():
    """Start Windows Defender quick scan"""
    return SecurityService.start_quick_scan()


@router.post("/defender/scan/full")
async def start_full_scan():
    """Start Windows Defender full scan"""
    return SecurityService.start_full_scan()


@router.post("/defender/scan/custom")
async def scan_custom_path(request: ScanPathRequest):
    """Scan a specific path"""
    return SecurityService.scan_path(request.path)


@router.post("/defender/update")
async def update_signatures():
    """Update Windows Defender signatures"""
    return SecurityService.update_signatures()


@router.get("/defender/threats")
async def get_threat_history():
    """Get detected threats history"""
    return SecurityService.get_threat_history()


# ============== FIREWALL ==============

@router.get("/firewall/status")
async def get_firewall_status():
    """Get Windows Firewall status"""
    return SecurityService.get_firewall_status()


@router.post("/firewall/profile")
async def set_firewall_profile(request: FirewallProfileRequest):
    """Enable/disable firewall profile"""
    return SecurityService.set_firewall_profile(request.profile, request.enabled)


@router.get("/firewall/rules")
async def get_firewall_rules(direction: str = Query("Inbound", enum=["Inbound", "Outbound"])):
    """Get firewall rules"""
    return SecurityService.get_firewall_rules(direction)


@router.post("/firewall/rule")
async def toggle_firewall_rule(request: FirewallRuleRequest):
    """Enable/disable a firewall rule"""
    return SecurityService.toggle_firewall_rule(request.rule_name, request.enabled)


# ============== PRIVACY ==============

@router.get("/privacy/settings")
async def get_privacy_settings():
    """Get privacy/telemetry settings"""
    return SecurityService.get_privacy_settings()


@router.post("/privacy/setting")
async def apply_privacy_setting(request: PrivacySettingRequest):
    """Apply a privacy setting"""
    return SecurityService.apply_privacy_setting(request.setting_id, request.disable)


@router.post("/privacy/clear-telemetry")
async def clear_telemetry():
    """Clear telemetry and tracking data"""
    return SecurityService.clear_telemetry_data()


@router.post("/privacy/preset")
async def apply_privacy_preset(request: PrivacyPresetRequest):
    """Apply privacy preset (minimal, balanced, maximum)"""
    return SecurityService.apply_privacy_preset(request.preset)
