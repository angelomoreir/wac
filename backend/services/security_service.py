"""
Security Service - Windows Updates, Malware Scan, Firewall, Privacy
"""
import subprocess
import os
import platform
import json
from typing import Dict, Any, List
from backend.database import log_action

IS_WINDOWS = platform.system() == "Windows"
if IS_WINDOWS:
    import winreg


class SecurityService:
    """Service for security-related tasks"""
    
    # ============== WINDOWS UPDATES ==============
    
    @staticmethod
    def check_windows_updates() -> Dict[str, Any]:
        """Check for available Windows updates"""
        result = {"success": False, "updates": [], "pending_reboot": False}
        
        try:
            ps_cmd = '''
            $UpdateSession = New-Object -ComObject Microsoft.Update.Session
            $UpdateSearcher = $UpdateSession.CreateUpdateSearcher()
            $pendingReboot = Test-Path "HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\WindowsUpdate\\Auto Update\\RebootRequired"
            $SearchResult = $UpdateSearcher.Search("IsInstalled=0")
            $updates = @()
            foreach ($Update in $SearchResult.Updates) {
                $updates += [PSCustomObject]@{
                    Title = $Update.Title
                    KBArticleIDs = ($Update.KBArticleIDs -join ",")
                    IsMandatory = $Update.IsMandatory
                    IsDownloaded = $Update.IsDownloaded
                    MaxDownloadSize = $Update.MaxDownloadSize
                    Severity = if ($Update.MsrcSeverity) { $Update.MsrcSeverity } else { "Unspecified" }
                }
            }
            [PSCustomObject]@{ PendingReboot = $pendingReboot; UpdateCount = $updates.Count; Updates = $updates } | ConvertTo-Json -Depth 3
            '''
            proc = subprocess.run(["powershell", "-Command", ps_cmd], capture_output=True, text=True, timeout=120)
            
            if proc.returncode == 0 and proc.stdout.strip():
                data = json.loads(proc.stdout)
                result["pending_reboot"] = data.get("PendingReboot", False)
                result["update_count"] = data.get("UpdateCount", 0)
                updates = data.get("Updates", [])
                if not isinstance(updates, list):
                    updates = [updates] if updates else []
                for upd in updates:
                    result["updates"].append({
                        "title": upd.get("Title", ""),
                        "kb": upd.get("KBArticleIDs", ""),
                        "mandatory": upd.get("IsMandatory", False),
                        "downloaded": upd.get("IsDownloaded", False),
                        "size_mb": round(upd.get("MaxDownloadSize", 0) / (1024 * 1024), 2),
                        "severity": upd.get("Severity", "Unspecified")
                    })
                result["success"] = True
            else:
                result["error"] = proc.stderr or "Failed to check updates"
            log_action("INFO", "security", "check_windows_updates", f"Found {result.get('update_count', 0)} updates")
        except Exception as e:
            result["error"] = str(e)
            log_action("ERROR", "security", "check_windows_updates", str(e), "error")
        return result
    
    @staticmethod
    def get_update_history() -> Dict[str, Any]:
        """Get Windows update history"""
        result = {"success": False, "history": []}
        try:
            ps_cmd = '''
            $Session = New-Object -ComObject Microsoft.Update.Session
            $Searcher = $Session.CreateUpdateSearcher()
            $HistoryCount = $Searcher.GetTotalHistoryCount()
            $Searcher.QueryHistory(0, [Math]::Min($HistoryCount, 30)) | ForEach-Object {
                [PSCustomObject]@{
                    Title = $_.Title
                    Date = $_.Date.ToString("yyyy-MM-dd HH:mm")
                    ResultCode = switch ($_.ResultCode) { 2 {"Success"} 4 {"Failed"} default {"Other"} }
                }
            } | ConvertTo-Json
            '''
            proc = subprocess.run(["powershell", "-Command", ps_cmd], capture_output=True, text=True, timeout=60)
            if proc.returncode == 0 and proc.stdout.strip():
                history = json.loads(proc.stdout)
                result["history"] = history if isinstance(history, list) else [history] if history else []
                result["success"] = True
            log_action("INFO", "security", "get_update_history", f"Retrieved {len(result['history'])} items")
        except Exception as e:
            result["error"] = str(e)
        return result
    
    @staticmethod
    def trigger_update_check() -> Dict[str, Any]:
        """Trigger Windows Update detection"""
        result = {"success": False, "message": ""}
        try:
            ps_cmd = 'Start-Service wuauserv -EA SilentlyContinue; (New-Object -ComObject Microsoft.Update.AutoUpdate).DetectNow()'
            subprocess.run(["powershell", "-Command", ps_cmd], capture_output=True, timeout=30)
            result["success"] = True
            result["message"] = "Update check triggered. Check Windows Update for progress."
            log_action("INFO", "security", "trigger_update_check", "Triggered")
        except Exception as e:
            result["error"] = str(e)
        return result

    # ============== WINDOWS DEFENDER ==============
    
    @staticmethod
    def get_defender_status() -> Dict[str, Any]:
        """Get Windows Defender status"""
        result = {"success": False, "status": {}}
        try:
            ps_cmd = 'Get-MpComputerStatus | Select-Object AntivirusEnabled,RealTimeProtectionEnabled,BehaviorMonitorEnabled,AntivirusSignatureLastUpdated,FullScanAge,QuickScanAge,AMEngineVersion,AntivirusSignatureVersion | ConvertTo-Json'
            proc = subprocess.run(["powershell", "-Command", ps_cmd], capture_output=True, text=True, timeout=30)
            if proc.returncode == 0 and proc.stdout.strip():
                data = json.loads(proc.stdout)
                result["status"] = {
                    "antivirus_enabled": data.get("AntivirusEnabled", False),
                    "realtime_protection": data.get("RealTimeProtectionEnabled", False),
                    "behavior_monitor": data.get("BehaviorMonitorEnabled", False),
                    "engine_version": data.get("AMEngineVersion", ""),
                    "signature_version": data.get("AntivirusSignatureVersion", ""),
                    "last_update": str(data.get("AntivirusSignatureLastUpdated", ""))[:19],
                    "full_scan_age_days": data.get("FullScanAge", -1),
                    "quick_scan_age_days": data.get("QuickScanAge", -1)
                }
                result["success"] = True
            else:
                result["error"] = "Windows Defender not available"
            log_action("INFO", "security", "get_defender_status", "Retrieved status")
        except Exception as e:
            result["error"] = str(e)
        return result
    
    @staticmethod
    def start_quick_scan() -> Dict[str, Any]:
        """Start Windows Defender quick scan"""
        result = {"success": False, "message": ""}
        try:
            subprocess.Popen(["powershell", "-Command", "Start-MpScan -ScanType QuickScan"], stdout=subprocess.PIPE)
            result["success"] = True
            result["message"] = "Quick scan started. Check Windows Security for progress."
            log_action("INFO", "security", "start_quick_scan", "Started")
        except Exception as e:
            result["error"] = str(e)
        return result
    
    @staticmethod
    def start_full_scan() -> Dict[str, Any]:
        """Start Windows Defender full scan"""
        result = {"success": False, "message": ""}
        try:
            subprocess.Popen(["powershell", "-Command", "Start-MpScan -ScanType FullScan"], stdout=subprocess.PIPE)
            result["success"] = True
            result["message"] = "Full scan started. This may take a while."
            log_action("INFO", "security", "start_full_scan", "Started")
        except Exception as e:
            result["error"] = str(e)
        return result
    
    @staticmethod
    def scan_path(path: str) -> Dict[str, Any]:
        """Scan a specific path"""
        result = {"success": False, "message": ""}
        try:
            if not os.path.exists(path):
                return {"success": False, "error": "Path does not exist"}
            subprocess.Popen(["powershell", "-Command", f'Start-MpScan -ScanType CustomScan -ScanPath "{path}"'], stdout=subprocess.PIPE)
            result["success"] = True
            result["message"] = f"Scanning {path}"
            log_action("INFO", "security", "scan_path", f"Scanning: {path}")
        except Exception as e:
            result["error"] = str(e)
        return result
    
    @staticmethod
    def update_signatures() -> Dict[str, Any]:
        """Update Windows Defender signatures"""
        result = {"success": False, "message": ""}
        try:
            proc = subprocess.run(["powershell", "-Command", "Update-MpSignature"], capture_output=True, text=True, timeout=120)
            result["success"] = proc.returncode == 0
            result["message"] = "Signatures updated" if result["success"] else proc.stderr
            log_action("INFO", "security", "update_signatures", result["message"])
        except Exception as e:
            result["error"] = str(e)
        return result
    
    @staticmethod
    def get_threat_history() -> Dict[str, Any]:
        """Get detected threats"""
        result = {"success": False, "threats": []}
        try:
            ps_cmd = 'Get-MpThreatDetection | Select-Object -First 20 ThreatID,ProcessName,InitialDetectionTime,ActionSuccess | ConvertTo-Json'
            proc = subprocess.run(["powershell", "-Command", ps_cmd], capture_output=True, text=True, timeout=30)
            if proc.returncode == 0 and proc.stdout.strip():
                threats = json.loads(proc.stdout)
                result["threats"] = threats if isinstance(threats, list) else [threats] if threats else []
            result["success"] = True
        except Exception as e:
            result["error"] = str(e)
        return result

    # ============== FIREWALL ==============
    
    @staticmethod
    def get_firewall_status() -> Dict[str, Any]:
        """Get Windows Firewall status"""
        result = {"success": False, "profiles": {}}
        try:
            ps_cmd = 'Get-NetFirewallProfile | Select-Object Name,Enabled,DefaultInboundAction,DefaultOutboundAction | ConvertTo-Json'
            proc = subprocess.run(["powershell", "-Command", ps_cmd], capture_output=True, text=True, timeout=30)
            if proc.returncode == 0 and proc.stdout.strip():
                profiles = json.loads(proc.stdout)
                if not isinstance(profiles, list):
                    profiles = [profiles]
                for p in profiles:
                    name = p.get("Name", "Unknown")
                    result["profiles"][name.lower()] = {
                        "name": name,
                        "enabled": p.get("Enabled", False),
                        "inbound": "Block" if p.get("DefaultInboundAction") == 1 else "Allow",
                        "outbound": "Block" if p.get("DefaultOutboundAction") == 1 else "Allow"
                    }
                result["success"] = True
            log_action("INFO", "security", "get_firewall_status", "Retrieved")
        except Exception as e:
            result["error"] = str(e)
        return result
    
    @staticmethod
    def set_firewall_profile(profile: str, enabled: bool) -> Dict[str, Any]:
        """Enable/disable firewall profile"""
        result = {"success": False, "message": ""}
        try:
            profile = profile.capitalize()
            if profile not in ["Domain", "Private", "Public"]:
                return {"success": False, "error": "Invalid profile"}
            proc = subprocess.run(
                ["powershell", "-Command", f'Set-NetFirewallProfile -Profile {profile} -Enabled {"True" if enabled else "False"}'],
                capture_output=True, text=True, timeout=30
            )
            result["success"] = proc.returncode == 0
            result["message"] = f"{profile} firewall {'enabled' if enabled else 'disabled'}" if result["success"] else proc.stderr
            log_action("INFO", "security", "set_firewall_profile", f"{profile}={enabled}")
        except Exception as e:
            result["error"] = str(e)
        return result
    
    @staticmethod
    def get_firewall_rules(direction: str = "Inbound") -> Dict[str, Any]:
        """Get firewall rules"""
        result = {"success": False, "rules": []}
        try:
            ps_cmd = f"Get-NetFirewallRule -Direction {direction} -Enabled True | Select-Object -First 100 Name,DisplayName,Action,Profile | ConvertTo-Json"
            proc = subprocess.run(["powershell", "-Command", ps_cmd], capture_output=True, text=True, timeout=60)
            if proc.returncode == 0 and proc.stdout.strip():
                rules = json.loads(proc.stdout)
                rules = rules if isinstance(rules, list) else [rules] if rules else []
                for r in rules:
                    result["rules"].append({
                        "name": r.get("Name", ""),
                        "display_name": r.get("DisplayName", ""),
                        "action": "Allow" if r.get("Action") == 2 else "Block",
                        "profile": str(r.get("Profile", ""))
                    })
                result["success"] = True
        except Exception as e:
            result["error"] = str(e)
        return result
    
    @staticmethod
    def toggle_firewall_rule(rule_name: str, enabled: bool) -> Dict[str, Any]:
        """Enable/disable firewall rule"""
        result = {"success": False, "message": ""}
        try:
            action = "Enable" if enabled else "Disable"
            proc = subprocess.run(
                ["powershell", "-Command", f'{action}-NetFirewallRule -Name "{rule_name}"'],
                capture_output=True, text=True, timeout=30
            )
            result["success"] = proc.returncode == 0
            result["message"] = f"Rule {action.lower()}d" if result["success"] else proc.stderr
        except Exception as e:
            result["error"] = str(e)
        return result

    # ============== PRIVACY / TELEMETRY ==============
    
    @staticmethod
    def get_privacy_settings() -> Dict[str, Any]:
        """Get privacy/telemetry settings"""
        result = {"success": True, "settings": []}
        checks = [
            ("telemetry", "Telemetry", "Diagnostic data collection", winreg.HKEY_LOCAL_MACHINE,
             r"SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\DataCollection", "AllowTelemetry", 0),
            ("advertising_id", "Advertising ID", "Apps use advertising ID", winreg.HKEY_CURRENT_USER,
             r"Software\Microsoft\Windows\CurrentVersion\AdvertisingInfo", "Enabled", 0),
            ("tailored_experiences", "Tailored Experiences", "Personalized tips and ads", winreg.HKEY_CURRENT_USER,
             r"Software\Microsoft\Windows\CurrentVersion\Privacy", "TailoredExperiencesWithDiagnosticDataEnabled", 0),
            ("feedback", "Feedback Frequency", "Windows feedback requests", winreg.HKEY_CURRENT_USER,
             r"Software\Microsoft\Siuf\Rules", "NumberOfSIUFInPeriod", 0),
            ("web_search", "Web Search", "Web results in Start search", winreg.HKEY_CURRENT_USER,
             r"Software\Microsoft\Windows\CurrentVersion\Search", "BingSearchEnabled", 0),
            ("cortana", "Cortana", "Cortana assistant", winreg.HKEY_CURRENT_USER,
             r"Software\Microsoft\Windows\CurrentVersion\Search", "CortanaConsent", 0),
        ]
        for cid, name, desc, hive, path, val_name, rec in checks:
            setting = {"id": cid, "name": name, "description": desc, "current": "Unknown", "recommended": rec, "enabled": None}
            try:
                key = winreg.OpenKey(hive, path, 0, winreg.KEY_READ)
                val, _ = winreg.QueryValueEx(key, val_name)
                winreg.CloseKey(key)
                setting["current"] = val
                setting["enabled"] = val != 0
            except FileNotFoundError:
                setting["current"] = "Not set"
            except Exception:
                pass
            result["settings"].append(setting)
        return result
    
    @staticmethod
    def apply_privacy_setting(setting_id: str, disable: bool) -> Dict[str, Any]:
        """Apply privacy setting (disable=more private)"""
        result = {"success": False, "message": "", "restart_required": False}
        settings = {
            "telemetry": (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\DataCollection", "AllowTelemetry", 0, 3, True),
            "advertising_id": (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\AdvertisingInfo", "Enabled", 0, 1, False),
            "tailored_experiences": (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Privacy", "TailoredExperiencesWithDiagnosticDataEnabled", 0, 1, False),
            "feedback": (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Siuf\Rules", "NumberOfSIUFInPeriod", 0, 1, False),
            "web_search": (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Search", "BingSearchEnabled", 0, 1, False),
            "cortana": (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Search", "CortanaConsent", 0, 1, False),
        }
        if setting_id not in settings:
            return {"success": False, "error": "Unknown setting"}
        
        hive, path, val_name, disable_val, enable_val, needs_admin = settings[setting_id]
        value = disable_val if disable else enable_val
        
        try:
            if needs_admin:
                hive_str = "HKLM" if hive == winreg.HKEY_LOCAL_MACHINE else "HKCU"
                cmd = f'reg add "{hive_str}\\{path}" /v {val_name} /t REG_DWORD /d {value} /f'
                proc = subprocess.run(cmd, shell=True, capture_output=True, text=True)
                result["success"] = proc.returncode == 0
            else:
                try:
                    key = winreg.OpenKey(hive, path, 0, winreg.KEY_SET_VALUE)
                except FileNotFoundError:
                    key = winreg.CreateKey(hive, path)
                winreg.SetValueEx(key, val_name, 0, winreg.REG_DWORD, value)
                winreg.CloseKey(key)
                result["success"] = True
            
            result["message"] = f"{setting_id} {'disabled' if disable else 'enabled'}"
            log_action("INFO", "security", "apply_privacy_setting", f"{setting_id}={not disable}")
        except Exception as e:
            result["error"] = str(e)
        return result
    
    @staticmethod
    def clear_telemetry_data() -> Dict[str, Any]:
        """Clear telemetry and tracking data"""
        result = {"success": False, "cleared": [], "errors": []}
        
        paths_to_clear = [
            (os.path.expandvars(r"%ProgramData%\Microsoft\Diagnosis"), "Diagnostic data"),
            (os.path.expandvars(r"%LocalAppData%\Microsoft\Windows\WebCache"), "Web cache"),
            (os.path.expandvars(r"%LocalAppData%\Microsoft\Windows\Explorer"), "Explorer cache"),
        ]
        
        for path, name in paths_to_clear:
            try:
                if os.path.exists(path):
                    for f in os.listdir(path):
                        fp = os.path.join(path, f)
                        try:
                            if os.path.isfile(fp):
                                os.remove(fp)
                        except:
                            pass
                    result["cleared"].append(name)
            except Exception as e:
                result["errors"].append(f"{name}: {str(e)}")
        
        # Stop telemetry services
        services = ["DiagTrack", "dmwappushservice"]
        for svc in services:
            try:
                subprocess.run(f'sc stop {svc}', shell=True, capture_output=True, timeout=10)
                subprocess.run(f'sc config {svc} start= disabled', shell=True, capture_output=True, timeout=10)
                result["cleared"].append(f"Service: {svc}")
            except:
                pass
        
        result["success"] = len(result["cleared"]) > 0
        log_action("INFO", "security", "clear_telemetry_data", f"Cleared {len(result['cleared'])} items")
        return result
    
    @staticmethod
    def apply_privacy_preset(preset: str) -> Dict[str, Any]:
        """Apply privacy preset (minimal, balanced, maximum)"""
        result = {"success": False, "applied": [], "message": ""}
        
        presets = {
            "minimal": [],  # Don't change anything
            "balanced": ["advertising_id", "feedback", "tailored_experiences"],
            "maximum": ["telemetry", "advertising_id", "feedback", "tailored_experiences", "web_search", "cortana"]
        }
        
        if preset not in presets:
            return {"success": False, "error": "Invalid preset. Use: minimal, balanced, maximum"}
        
        for setting_id in presets[preset]:
            res = SecurityService.apply_privacy_setting(setting_id, disable=True)
            if res.get("success"):
                result["applied"].append(setting_id)
        
        result["success"] = True
        result["message"] = f"Applied {preset} privacy preset ({len(result['applied'])} settings)"
        log_action("INFO", "security", "apply_privacy_preset", preset)
        return result
