"""
Windows Services Manager Service
"""
import subprocess
import platform
from typing import Dict, Any, List
from backend.database import log_action

IS_WINDOWS = platform.system() == "Windows"


class ServicesService:
    """Service for managing Windows services"""
    
    @staticmethod
    def list_services() -> Dict[str, Any]:
        """List all Windows services"""
        if not IS_WINDOWS:
            return {"services": [], "count": 0, "message": "Only available on Windows"}
        
        try:
            result = subprocess.run(
                ['powershell', '-Command', 
                 'Get-Service | Select-Object Name, DisplayName, Status, StartType | ConvertTo-Json'],
                capture_output=True, text=True, timeout=30
            )
            
            if result.returncode != 0:
                raise Exception(result.stderr)
            
            import json
            services_data = json.loads(result.stdout) if result.stdout else []
            
            # Ensure it's a list
            if isinstance(services_data, dict):
                services_data = [services_data]
            
            services = []
            for svc in services_data:
                status_val = svc.get("Status", {})
                start_type_val = svc.get("StartType", {})
                
                # Handle PowerShell object format
                if isinstance(status_val, dict):
                    status = status_val.get("Value", str(status_val.get("value", 0)))
                else:
                    status = str(status_val)
                
                if isinstance(start_type_val, dict):
                    start_type = start_type_val.get("Value", str(start_type_val.get("value", 0)))
                else:
                    start_type = str(start_type_val)
                
                # Map status codes to names
                status_map = {"0": "Stopped", "1": "StartPending", "2": "StopPending", 
                              "3": "Running", "4": "Running"}
                status_name = status_map.get(status, status)
                
                services.append({
                    "name": svc.get("Name", ""),
                    "display_name": svc.get("DisplayName", svc.get("Name", "")),
                    "status": status_name,
                    "start_type": start_type
                })
            
            log_action("INFO", "services", "list_services", f"Found {len(services)} services")
            return {"services": services, "count": len(services)}
            
        except Exception as e:
            log_action("ERROR", "services", "list_services", str(e), "error")
            return {"services": [], "error": str(e)}
    
    @staticmethod
    def get_service_info(service_name: str) -> Dict[str, Any]:
        """Get detailed info about a specific service"""
        try:
            result = subprocess.run(
                ['powershell', '-Command', 
                 f'Get-Service -Name "{service_name}" | Select-Object * | ConvertTo-Json'],
                capture_output=True, text=True, timeout=15
            )
            
            if result.returncode != 0:
                return {"success": False, "error": result.stderr}
            
            import json
            service_data = json.loads(result.stdout) if result.stdout else {}
            
            return {"success": True, "service": service_data}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    @staticmethod
    def start_service(service_name: str) -> Dict[str, Any]:
        """Start a Windows service"""
        try:
            log_action("INFO", "services", "start_service", f"Starting service: {service_name}")
            
            result = subprocess.run(
                ['powershell', '-Command', f'Start-Service -Name "{service_name}"'],
                capture_output=True, text=True, timeout=30
            )
            
            if result.returncode != 0:
                log_action("ERROR", "services", "start_service", result.stderr, "error")
                return {"success": False, "message": result.stderr}
            
            log_action("INFO", "services", "start_service", f"Started service: {service_name}")
            return {"success": True, "message": f"Service '{service_name}' started successfully"}
            
        except subprocess.TimeoutExpired:
            return {"success": False, "message": "Operation timed out"}
        except Exception as e:
            log_action("ERROR", "services", "start_service", str(e), "error")
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def stop_service(service_name: str) -> Dict[str, Any]:
        """Stop a Windows service"""
        try:
            log_action("INFO", "services", "stop_service", f"Stopping service: {service_name}")
            
            result = subprocess.run(
                ['powershell', '-Command', f'Stop-Service -Name "{service_name}" -Force'],
                capture_output=True, text=True, timeout=30
            )
            
            if result.returncode != 0:
                log_action("ERROR", "services", "stop_service", result.stderr, "error")
                return {"success": False, "message": result.stderr}
            
            log_action("INFO", "services", "stop_service", f"Stopped service: {service_name}")
            return {"success": True, "message": f"Service '{service_name}' stopped successfully"}
            
        except subprocess.TimeoutExpired:
            return {"success": False, "message": "Operation timed out"}
        except Exception as e:
            log_action("ERROR", "services", "stop_service", str(e), "error")
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def restart_service(service_name: str) -> Dict[str, Any]:
        """Restart a Windows service"""
        try:
            log_action("INFO", "services", "restart_service", f"Restarting service: {service_name}")
            
            result = subprocess.run(
                ['powershell', '-Command', f'Restart-Service -Name "{service_name}" -Force'],
                capture_output=True, text=True, timeout=60
            )
            
            if result.returncode != 0:
                log_action("ERROR", "services", "restart_service", result.stderr, "error")
                return {"success": False, "message": result.stderr}
            
            log_action("INFO", "services", "restart_service", f"Restarted service: {service_name}")
            return {"success": True, "message": f"Service '{service_name}' restarted successfully"}
            
        except subprocess.TimeoutExpired:
            return {"success": False, "message": "Operation timed out"}
        except Exception as e:
            log_action("ERROR", "services", "restart_service", str(e), "error")
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def set_service_startup_type(service_name: str, startup_type: str) -> Dict[str, Any]:
        """Set service startup type (Automatic, Manual, Disabled)"""
        valid_types = ["Automatic", "Manual", "Disabled", "Boot", "System"]
        if startup_type not in valid_types:
            return {"success": False, "message": f"Invalid startup type. Valid: {valid_types}"}
        
        try:
            log_action("INFO", "services", "set_startup_type", 
                      f"Setting {service_name} to {startup_type}")
            
            result = subprocess.run(
                ['powershell', '-Command', 
                 f'Set-Service -Name "{service_name}" -StartupType {startup_type}'],
                capture_output=True, text=True, timeout=15
            )
            
            if result.returncode != 0:
                log_action("ERROR", "services", "set_startup_type", result.stderr, "error")
                return {"success": False, "message": result.stderr}
            
            return {
                "success": True, 
                "message": f"Service '{service_name}' startup type set to {startup_type}"
            }
            
        except Exception as e:
            log_action("ERROR", "services", "set_startup_type", str(e), "error")
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def search_services(query: str) -> Dict[str, Any]:
        """Search services by name or display name"""
        try:
            all_services = ServicesService.list_services()
            if "error" in all_services:
                return all_services
            
            query_lower = query.lower()
            filtered = [
                s for s in all_services["services"]
                if query_lower in s["name"].lower() or query_lower in s["display_name"].lower()
            ]
            
            return {"services": filtered, "count": len(filtered)}
            
        except Exception as e:
            return {"services": [], "error": str(e)}
    
    @staticmethod
    def get_critical_services_status() -> Dict[str, Any]:
        """Get status of critical Windows services"""
        critical_services = [
            "wuauserv",      # Windows Update
            "BITS",          # Background Intelligent Transfer
            "Dnscache",      # DNS Client
            "Dhcp",          # DHCP Client
            "EventLog",      # Windows Event Log
            "PlugPlay",      # Plug and Play
            "Spooler",       # Print Spooler
            "Winmgmt",       # Windows Management Instrumentation
            "LanmanServer",  # Server
            "LanmanWorkstation",  # Workstation
        ]
        
        statuses = []
        for svc_name in critical_services:
            try:
                result = subprocess.run(
                    ['powershell', '-Command', 
                     f'(Get-Service -Name "{svc_name}" -ErrorAction SilentlyContinue).Status'],
                    capture_output=True, text=True, timeout=5
                )
                status = result.stdout.strip() if result.returncode == 0 else "Unknown"
                statuses.append({
                    "name": svc_name,
                    "status": status
                })
            except:
                statuses.append({"name": svc_name, "status": "Unknown"})
        
        return {"critical_services": statuses}
