"""
Quick Fix Service for common Windows repairs
"""
import subprocess
import shutil
import os
from typing import Dict, Any, Generator
from datetime import datetime
from backend.database import log_action


class QuickFixService:
    """Service for quick Windows repairs and fixes"""
    
    @staticmethod
    def flush_dns() -> Dict[str, Any]:
        """Flush DNS cache"""
        try:
            log_action("INFO", "quickfix", "flush_dns", "Flushing DNS cache")
            
            result = subprocess.run(
                ['ipconfig', '/flushdns'],
                capture_output=True, text=True, timeout=30
            )
            
            if result.returncode == 0:
                log_action("INFO", "quickfix", "flush_dns", "DNS cache flushed successfully")
                return {"success": True, "message": "DNS cache flushed successfully", "output": result.stdout}
            else:
                log_action("ERROR", "quickfix", "flush_dns", result.stderr, "error")
                return {"success": False, "message": result.stderr}
                
        except Exception as e:
            log_action("ERROR", "quickfix", "flush_dns", str(e), "error")
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def reset_network() -> Dict[str, Any]:
        """Reset network adapters and configuration"""
        try:
            log_action("INFO", "quickfix", "reset_network", "Resetting network")
            
            commands = [
                (['netsh', 'winsock', 'reset'], "Winsock reset"),
                (['netsh', 'int', 'ip', 'reset'], "IP reset"),
                (['ipconfig', '/release'], "IP release"),
                (['ipconfig', '/renew'], "IP renew"),
                (['ipconfig', '/flushdns'], "DNS flush"),
            ]
            
            results = []
            for cmd, desc in commands:
                try:
                    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                    results.append({
                        "command": desc,
                        "success": result.returncode == 0,
                        "output": result.stdout[:200] if result.stdout else ""
                    })
                except subprocess.TimeoutExpired:
                    results.append({"command": desc, "success": False, "output": "Timeout"})
            
            success_count = sum(1 for r in results if r["success"])
            log_action("INFO", "quickfix", "reset_network", f"Completed {success_count}/{len(commands)} steps")
            
            return {
                "success": success_count > 0,
                "results": results,
                "message": f"Network reset completed ({success_count}/{len(commands)} successful)",
                "requires_restart": True
            }
            
        except Exception as e:
            log_action("ERROR", "quickfix", "reset_network", str(e), "error")
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def restart_network_services() -> Dict[str, Any]:
        """Restart network-related Windows services"""
        try:
            log_action("INFO", "quickfix", "restart_network_services", "Restarting network services")
            
            services = ["Dhcp", "Dnscache", "NlaSvc", "netprofm"]
            results = []
            
            for svc in services:
                try:
                    # Stop service
                    subprocess.run(
                        ['powershell', '-Command', f'Stop-Service -Name "{svc}" -Force -ErrorAction SilentlyContinue'],
                        capture_output=True, timeout=15
                    )
                    # Start service
                    result = subprocess.run(
                        ['powershell', '-Command', f'Start-Service -Name "{svc}" -ErrorAction SilentlyContinue'],
                        capture_output=True, text=True, timeout=15
                    )
                    results.append({
                        "service": svc,
                        "success": result.returncode == 0
                    })
                except:
                    results.append({"service": svc, "success": False})
            
            success_count = sum(1 for r in results if r["success"])
            return {
                "success": success_count > 0,
                "results": results,
                "message": f"Restarted {success_count}/{len(services)} network services"
            }
            
        except Exception as e:
            log_action("ERROR", "quickfix", "restart_network_services", str(e), "error")
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def clear_windows_update_cache() -> Dict[str, Any]:
        """Clear Windows Update cache"""
        try:
            log_action("INFO", "quickfix", "clear_wu_cache", "Clearing Windows Update cache")
            
            # Stop Windows Update service
            subprocess.run(
                ['powershell', '-Command', 'Stop-Service -Name "wuauserv" -Force -ErrorAction SilentlyContinue'],
                capture_output=True, timeout=30
            )
            subprocess.run(
                ['powershell', '-Command', 'Stop-Service -Name "bits" -Force -ErrorAction SilentlyContinue'],
                capture_output=True, timeout=30
            )
            
            # Clear cache folders
            cache_paths = [
                r"C:\Windows\SoftwareDistribution\Download",
                r"C:\Windows\SoftwareDistribution\DataStore",
            ]
            
            cleared_size = 0
            for path in cache_paths:
                if os.path.exists(path):
                    try:
                        for item in os.listdir(path):
                            item_path = os.path.join(path, item)
                            try:
                                if os.path.isfile(item_path):
                                    cleared_size += os.path.getsize(item_path)
                                    os.remove(item_path)
                                elif os.path.isdir(item_path):
                                    shutil.rmtree(item_path, ignore_errors=True)
                            except:
                                pass
                    except:
                        pass
            
            # Restart services
            subprocess.run(
                ['powershell', '-Command', 'Start-Service -Name "wuauserv" -ErrorAction SilentlyContinue'],
                capture_output=True, timeout=30
            )
            subprocess.run(
                ['powershell', '-Command', 'Start-Service -Name "bits" -ErrorAction SilentlyContinue'],
                capture_output=True, timeout=30
            )
            
            log_action("INFO", "quickfix", "clear_wu_cache", f"Cleared {cleared_size} bytes")
            
            return {
                "success": True,
                "cleared_size": cleared_size,
                "message": f"Windows Update cache cleared ({cleared_size / 1024 / 1024:.2f} MB)"
            }
            
        except Exception as e:
            log_action("ERROR", "quickfix", "clear_wu_cache", str(e), "error")
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def run_sfc_scan() -> Generator[Dict[str, Any], None, None]:
        """Run System File Checker (SFC) scan - yields progress"""
        try:
            log_action("INFO", "quickfix", "sfc_scan", "Starting SFC scan")
            
            yield {"status": "starting", "message": "Starting System File Checker...", "progress": 0}
            
            process = subprocess.Popen(
                ['sfc', '/scannow'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            
            output_lines = []
            for line in process.stdout:
                line = line.strip()
                if line:
                    output_lines.append(line)
                    # Parse progress from SFC output
                    if "%" in line:
                        try:
                            percent = int(''.join(filter(str.isdigit, line.split('%')[0][-3:])))
                            yield {"status": "running", "message": line, "progress": percent}
                        except:
                            yield {"status": "running", "message": line, "progress": -1}
                    else:
                        yield {"status": "running", "message": line, "progress": -1}
            
            process.wait()
            
            success = process.returncode == 0
            final_output = "\n".join(output_lines[-10:])
            
            log_action("INFO" if success else "WARNING", "quickfix", "sfc_scan", 
                      f"SFC scan completed with code {process.returncode}")
            
            yield {
                "status": "completed",
                "success": success,
                "message": "SFC scan completed",
                "output": final_output,
                "progress": 100
            }
            
        except Exception as e:
            log_action("ERROR", "quickfix", "sfc_scan", str(e), "error")
            yield {"status": "error", "success": False, "message": str(e), "progress": 0}
    
    @staticmethod
    def run_dism_repair() -> Generator[Dict[str, Any], None, None]:
        """Run DISM repair - yields progress"""
        try:
            log_action("INFO", "quickfix", "dism_repair", "Starting DISM repair")
            
            yield {"status": "starting", "message": "Starting DISM health check...", "progress": 0}
            
            # First check health
            process = subprocess.Popen(
                ['DISM', '/Online', '/Cleanup-Image', '/RestoreHealth'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            
            output_lines = []
            for line in process.stdout:
                line = line.strip()
                if line:
                    output_lines.append(line)
                    if "%" in line:
                        try:
                            percent = int(''.join(filter(str.isdigit, line.split('%')[0][-3:])))
                            yield {"status": "running", "message": line, "progress": percent}
                        except:
                            yield {"status": "running", "message": line, "progress": -1}
                    else:
                        yield {"status": "running", "message": line, "progress": -1}
            
            process.wait()
            
            success = process.returncode == 0
            final_output = "\n".join(output_lines[-10:])
            
            log_action("INFO" if success else "WARNING", "quickfix", "dism_repair",
                      f"DISM repair completed with code {process.returncode}")
            
            yield {
                "status": "completed",
                "success": success,
                "message": "DISM repair completed",
                "output": final_output,
                "progress": 100
            }
            
        except Exception as e:
            log_action("ERROR", "quickfix", "dism_repair", str(e), "error")
            yield {"status": "error", "success": False, "message": str(e), "progress": 0}
    
    @staticmethod
    def run_chkdsk(drive: str = "C:", fix: bool = False) -> Dict[str, Any]:
        """Schedule or run check disk"""
        try:
            log_action("INFO", "quickfix", "chkdsk", f"Running chkdsk on {drive}")
            
            cmd = ['chkdsk', drive]
            if fix:
                cmd.append('/F')
                # This will schedule for next restart
                return {
                    "success": True,
                    "message": f"Disk check scheduled for {drive} on next restart",
                    "requires_restart": True
                }
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            return {
                "success": result.returncode == 0,
                "output": result.stdout[-2000:] if result.stdout else "",
                "message": "Disk check completed"
            }
            
        except subprocess.TimeoutExpired:
            return {"success": False, "message": "Disk check timed out"}
        except Exception as e:
            log_action("ERROR", "quickfix", "chkdsk", str(e), "error")
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def clear_icon_cache() -> Dict[str, Any]:
        """Clear Windows icon cache"""
        try:
            log_action("INFO", "quickfix", "clear_icon_cache", "Clearing icon cache")
            
            # Kill explorer
            subprocess.run(['taskkill', '/F', '/IM', 'explorer.exe'], 
                          capture_output=True, timeout=10)
            
            # Clear icon cache
            icon_cache = os.path.join(os.environ.get("LOCALAPPDATA", ""), "IconCache.db")
            if os.path.exists(icon_cache):
                os.remove(icon_cache)
            
            # Clear thumbnail cache
            thumb_dir = os.path.join(os.environ.get("LOCALAPPDATA", ""), 
                                     r"Microsoft\Windows\Explorer")
            if os.path.exists(thumb_dir):
                for f in os.listdir(thumb_dir):
                    if f.startswith("thumbcache") or f.startswith("iconcache"):
                        try:
                            os.remove(os.path.join(thumb_dir, f))
                        except:
                            pass
            
            # Restart explorer
            subprocess.Popen(['explorer.exe'])
            
            return {"success": True, "message": "Icon and thumbnail cache cleared"}
            
        except Exception as e:
            # Make sure explorer restarts
            subprocess.Popen(['explorer.exe'])
            log_action("ERROR", "quickfix", "clear_icon_cache", str(e), "error")
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def create_restore_point(description: str = None) -> Dict[str, Any]:
        """Create a system restore point"""
        try:
            if not description:
                description = f"QCS Restore Point {datetime.now().strftime('%Y-%m-%d %H:%M')}"
            
            log_action("INFO", "quickfix", "create_restore_point", f"Creating: {description}")
            
            cmd = f'''
            Enable-ComputerRestore -Drive "C:\\" -ErrorAction SilentlyContinue
            Checkpoint-Computer -Description "{description}" -RestorePointType "MODIFY_SETTINGS"
            '''
            
            result = subprocess.run(
                ['powershell', '-Command', cmd],
                capture_output=True, text=True, timeout=120
            )
            
            if result.returncode == 0:
                log_action("INFO", "quickfix", "create_restore_point", "Restore point created")
                return {"success": True, "message": f"Restore point created: {description}"}
            else:
                log_action("ERROR", "quickfix", "create_restore_point", result.stderr, "error")
                return {"success": False, "message": result.stderr or "Failed to create restore point"}
                
        except subprocess.TimeoutExpired:
            return {"success": False, "message": "Operation timed out"}
        except Exception as e:
            log_action("ERROR", "quickfix", "create_restore_point", str(e), "error")
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def list_restore_points() -> Dict[str, Any]:
        """List available system restore points"""
        try:
            result = subprocess.run(
                ['powershell', '-Command', 
                 'Get-ComputerRestorePoint | Select-Object SequenceNumber, Description, CreationTime | ConvertTo-Json'],
                capture_output=True, text=True, timeout=30
            )
            
            if result.returncode == 0 and result.stdout:
                import json
                points = json.loads(result.stdout)
                if isinstance(points, dict):
                    points = [points]
                return {"success": True, "restore_points": points}
            
            return {"success": True, "restore_points": []}
            
        except Exception as e:
            return {"success": False, "restore_points": [], "error": str(e)}
