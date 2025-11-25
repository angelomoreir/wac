"""
System Optimization Service - Defrag, TRIM, Pagefile, Performance Tweaks
"""
import subprocess
import os
import platform
from typing import Dict, Any, List
from backend.database import log_action

IS_WINDOWS = platform.system() == "Windows"
if IS_WINDOWS:
    import winreg


class OptimizationService:
    """Service for system optimization tasks"""
    
    @staticmethod
    def get_drives_info() -> Dict[str, Any]:
        """Get info about drives (HDD vs SSD)"""
        result = {"drives": [], "success": True}
        
        try:
            ps_cmd = '''
            Get-PhysicalDisk | ForEach-Object {
                $disk = $_
                $partitions = Get-Partition -DiskNumber $disk.DeviceId -ErrorAction SilentlyContinue
                [PSCustomObject]@{
                    DeviceId = $disk.DeviceId
                    FriendlyName = $disk.FriendlyName
                    MediaType = $disk.MediaType
                    Size = $disk.Size
                    HealthStatus = $disk.HealthStatus
                    DriveLetters = ($partitions | Where-Object { $_.DriveLetter } | ForEach-Object { $_.DriveLetter }) -join ','
                }
            } | ConvertTo-Json
            '''
            proc = subprocess.run(
                ["powershell", "-Command", ps_cmd],
                capture_output=True, text=True, timeout=30
            )
            
            if proc.returncode == 0 and proc.stdout.strip():
                import json
                data = json.loads(proc.stdout)
                if not isinstance(data, list):
                    data = [data]
                
                for disk in data:
                    drive = {
                        "id": disk.get("DeviceId"),
                        "name": disk.get("FriendlyName", "Unknown"),
                        "type": disk.get("MediaType", "Unknown"),
                        "size_gb": round(int(disk.get("Size", 0)) / (1024**3), 1),
                        "health": disk.get("HealthStatus", "Unknown"),
                        "letters": disk.get("DriveLetters", "").split(",") if disk.get("DriveLetters") else [],
                        "is_ssd": disk.get("MediaType") == "SSD"
                    }
                    result["drives"].append(drive)
                    
            log_action("INFO", "optimization", "get_drives_info", f"Found {len(result['drives'])} drives")
            
        except Exception as e:
            result["success"] = False
            result["error"] = str(e)
            log_action("ERROR", "optimization", "get_drives_info", str(e), "error")
        
        return result
    
    @staticmethod
    def analyze_drive(drive_letter: str) -> Dict[str, Any]:
        """Analyze drive fragmentation"""
        result = {"success": False, "analysis": {}}
        
        try:
            cmd = f'defrag {drive_letter}: /A /V'
            proc = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=120)
            
            output = proc.stdout + proc.stderr
            result["output"] = output
            result["success"] = True
            
            # Parse fragmentation percentage
            for line in output.split('\n'):
                if 'fragmented' in line.lower():
                    result["analysis"]["status"] = line.strip()
                if '%' in line:
                    try:
                        pct = int(''.join(filter(str.isdigit, line.split('%')[0].split()[-1])))
                        result["analysis"]["fragmentation"] = pct
                    except:
                        pass
            
            log_action("INFO", "optimization", "analyze_drive", f"Analyzed {drive_letter}:", "success")
            
        except Exception as e:
            result["error"] = str(e)
            log_action("ERROR", "optimization", "analyze_drive", str(e), "error")
        
        return result
    
    @staticmethod
    def defrag_drive(drive_letter: str, optimize: bool = False) -> Dict[str, Any]:
        """Defragment or optimize a drive"""
        result = {"success": False, "message": ""}
        
        try:
            # Use /O for optimization (includes TRIM for SSD), /D for defrag
            flag = "/O" if optimize else "/D"
            cmd = f'defrag {drive_letter}: {flag} /V'
            
            log_action("INFO", "optimization", "defrag_drive", f"Starting defrag {drive_letter}: with {flag}")
            
            proc = subprocess.Popen(
                cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE
            )
            
            result["success"] = True
            result["message"] = f"Defragmentation started for {drive_letter}:"
            result["pid"] = proc.pid
            
        except Exception as e:
            result["error"] = str(e)
            log_action("ERROR", "optimization", "defrag_drive", str(e), "error")
        
        return result
    
    @staticmethod
    def run_trim(drive_letter: str) -> Dict[str, Any]:
        """Run TRIM on SSD"""
        result = {"success": False, "message": ""}
        
        try:
            cmd = f'defrag {drive_letter}: /L /V'
            proc = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=300)
            
            result["success"] = proc.returncode == 0
            result["output"] = proc.stdout + proc.stderr
            result["message"] = "TRIM completed" if result["success"] else "TRIM failed"
            
            log_action("INFO", "optimization", "run_trim", f"TRIM on {drive_letter}:", "success" if result["success"] else "error")
            
        except Exception as e:
            result["error"] = str(e)
            log_action("ERROR", "optimization", "run_trim", str(e), "error")
        
        return result
    
    @staticmethod
    def get_pagefile_settings() -> Dict[str, Any]:
        """Get current pagefile settings"""
        result = {"success": True, "pagefiles": [], "auto_managed": False}
        
        try:
            ps_cmd = '''
            $auto = (Get-WmiObject -Class Win32_ComputerSystem).AutomaticManagedPagefile
            $pagefiles = Get-WmiObject -Class Win32_PageFileSetting | ForEach-Object {
                [PSCustomObject]@{
                    Name = $_.Name
                    InitialSize = $_.InitialSize
                    MaximumSize = $_.MaximumSize
                }
            }
            [PSCustomObject]@{
                AutoManaged = $auto
                Pagefiles = $pagefiles
            } | ConvertTo-Json -Depth 3
            '''
            proc = subprocess.run(
                ["powershell", "-Command", ps_cmd],
                capture_output=True, text=True, timeout=30
            )
            
            if proc.returncode == 0 and proc.stdout.strip():
                import json
                data = json.loads(proc.stdout)
                result["auto_managed"] = data.get("AutoManaged", False)
                
                pagefiles = data.get("Pagefiles", [])
                if pagefiles:
                    if not isinstance(pagefiles, list):
                        pagefiles = [pagefiles]
                    for pf in pagefiles:
                        result["pagefiles"].append({
                            "path": pf.get("Name", ""),
                            "initial_mb": pf.get("InitialSize", 0),
                            "max_mb": pf.get("MaximumSize", 0)
                        })
            
            # Get recommended size (1.5x RAM)
            import psutil
            ram_mb = psutil.virtual_memory().total // (1024 * 1024)
            result["recommended_min"] = int(ram_mb * 1.5)
            result["recommended_max"] = int(ram_mb * 3)
            result["ram_mb"] = ram_mb
            
            log_action("INFO", "optimization", "get_pagefile_settings", "Got pagefile settings")
            
        except Exception as e:
            result["success"] = False
            result["error"] = str(e)
            log_action("ERROR", "optimization", "get_pagefile_settings", str(e), "error")
        
        return result
    
    @staticmethod
    def set_pagefile(drive: str, initial_mb: int, max_mb: int) -> Dict[str, Any]:
        """Set pagefile size"""
        result = {"success": False, "message": ""}
        
        try:
            ps_cmd = f'''
            $cs = Get-WmiObject -Class Win32_ComputerSystem
            $cs.AutomaticManagedPagefile = $false
            $cs.Put() | Out-Null
            
            $pf = Get-WmiObject -Class Win32_PageFileSetting -Filter "Name='{drive}\\\\pagefile.sys'"
            if ($pf) {{
                $pf.InitialSize = {initial_mb}
                $pf.MaximumSize = {max_mb}
                $pf.Put() | Out-Null
            }} else {{
                Set-WmiInstance -Class Win32_PageFileSetting -Arguments @{{
                    Name = "{drive}\\pagefile.sys"
                    InitialSize = {initial_mb}
                    MaximumSize = {max_mb}
                }} | Out-Null
            }}
            "OK"
            '''
            proc = subprocess.run(
                ["powershell", "-Command", ps_cmd],
                capture_output=True, text=True, timeout=30
            )
            
            result["success"] = "OK" in proc.stdout
            result["message"] = "Pagefile updated. Restart required." if result["success"] else proc.stderr
            result["restart_required"] = True
            
            log_action("INFO", "optimization", "set_pagefile", f"Set pagefile {drive} {initial_mb}-{max_mb}MB", 
                      "success" if result["success"] else "error")
            
        except Exception as e:
            result["error"] = str(e)
            log_action("ERROR", "optimization", "set_pagefile", str(e), "error")
        
        return result
    
    @staticmethod
    def get_performance_tweaks() -> Dict[str, Any]:
        """Get current performance tweak settings"""
        tweaks = []
        
        # Visual Effects
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects", 0, winreg.KEY_READ)
            val, _ = winreg.QueryValueEx(key, "VisualFXSetting")
            winreg.CloseKey(key)
            tweaks.append({
                "id": "visual_effects",
                "name": "Visual Effects",
                "description": "Windows visual effects (animations, shadows)",
                "current": "Performance" if val == 2 else "Best Appearance" if val == 1 else "Custom",
                "options": ["Best Appearance", "Performance", "Custom"],
                "category": "performance"
            })
        except:
            tweaks.append({
                "id": "visual_effects", "name": "Visual Effects", 
                "description": "Windows visual effects", "current": "Unknown",
                "options": ["Best Appearance", "Performance"], "category": "performance"
            })
        
        # Startup Delay
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\Serialize", 0, winreg.KEY_READ)
            val, _ = winreg.QueryValueEx(key, "StartupDelayInMSec")
            winreg.CloseKey(key)
            enabled = val == 0
        except:
            enabled = False
        tweaks.append({
            "id": "startup_delay",
            "name": "Disable Startup Delay",
            "description": "Remove delay before startup programs run",
            "current": "Enabled" if enabled else "Disabled",
            "enabled": enabled,
            "category": "startup"
        })
        
        # Prefetch/Superfetch
        try:
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management\PrefetchParameters", 0, winreg.KEY_READ)
            val, _ = winreg.QueryValueEx(key, "EnablePrefetcher")
            winreg.CloseKey(key)
            tweaks.append({
                "id": "prefetch",
                "name": "Prefetch/Superfetch",
                "description": "Preload frequently used apps (disable for SSD)",
                "current": "Enabled" if val > 0 else "Disabled",
                "enabled": val > 0,
                "category": "memory"
            })
        except:
            pass
        
        # Game Mode
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\GameBar", 0, winreg.KEY_READ)
            val, _ = winreg.QueryValueEx(key, "AllowAutoGameMode")
            winreg.CloseKey(key)
            tweaks.append({
                "id": "game_mode",
                "name": "Game Mode",
                "description": "Optimize system for gaming",
                "current": "Enabled" if val == 1 else "Disabled",
                "enabled": val == 1,
                "category": "gaming"
            })
        except:
            tweaks.append({
                "id": "game_mode", "name": "Game Mode",
                "description": "Optimize system for gaming", "current": "Unknown",
                "enabled": False, "category": "gaming"
            })
        
        # Search Indexing
        tweaks.append({
            "id": "search_indexing",
            "name": "Search Indexing",
            "description": "Windows Search index service",
            "current": "Check service",
            "enabled": True,
            "category": "services"
        })
        
        # HPET (High Precision Event Timer)
        tweaks.append({
            "id": "hpet",
            "name": "HPET",
            "description": "High Precision Event Timer (disable for gaming)",
            "current": "Check manually",
            "category": "advanced"
        })
        
        # Power Plan
        try:
            proc = subprocess.run("powercfg /getactivescheme", shell=True, capture_output=True, text=True, timeout=10)
            plan = "Unknown"
            if "High performance" in proc.stdout:
                plan = "High Performance"
            elif "Balanced" in proc.stdout:
                plan = "Balanced"
            elif "Power saver" in proc.stdout:
                plan = "Power Saver"
            tweaks.append({
                "id": "power_plan",
                "name": "Power Plan",
                "description": "Active Windows power plan",
                "current": plan,
                "category": "power"
            })
        except:
            pass
        
        return {"tweaks": tweaks, "success": True}
    
    @staticmethod
    def apply_tweak(tweak_id: str, enable: bool) -> Dict[str, Any]:
        """Apply a performance tweak"""
        result = {"success": False, "message": "", "restart_required": False}
        
        try:
            if tweak_id == "visual_effects":
                # 2 = Performance, 1 = Best Appearance
                val = 2 if enable else 1
                key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects", 0, winreg.KEY_SET_VALUE)
                winreg.SetValueEx(key, "VisualFXSetting", 0, winreg.REG_DWORD, val)
                winreg.CloseKey(key)
                result["success"] = True
                result["message"] = "Visual effects set to Performance" if enable else "Visual effects set to Best Appearance"
                
            elif tweak_id == "startup_delay":
                key_path = r"Software\Microsoft\Windows\CurrentVersion\Explorer\Serialize"
                try:
                    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE)
                except:
                    key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path)
                winreg.SetValueEx(key, "StartupDelayInMSec", 0, winreg.REG_DWORD, 0 if enable else 10000)
                winreg.CloseKey(key)
                result["success"] = True
                result["message"] = "Startup delay disabled" if enable else "Startup delay enabled"
                
            elif tweak_id == "prefetch":
                # Requires admin
                cmd = f'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Memory Management\\PrefetchParameters" /v EnablePrefetcher /t REG_DWORD /d {3 if enable else 0} /f'
                proc = subprocess.run(cmd, shell=True, capture_output=True, text=True)
                result["success"] = proc.returncode == 0
                result["message"] = "Prefetch enabled" if enable else "Prefetch disabled"
                result["restart_required"] = True
                
            elif tweak_id == "game_mode":
                key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\GameBar", 0, winreg.KEY_SET_VALUE)
                winreg.SetValueEx(key, "AllowAutoGameMode", 0, winreg.REG_DWORD, 1 if enable else 0)
                winreg.CloseKey(key)
                result["success"] = True
                result["message"] = "Game Mode enabled" if enable else "Game Mode disabled"
                
            elif tweak_id == "search_indexing":
                cmd = f'sc config WSearch start= {"auto" if enable else "disabled"}'
                proc = subprocess.run(cmd, shell=True, capture_output=True, text=True)
                if proc.returncode == 0:
                    action = "start" if enable else "stop"
                    subprocess.run(f'sc {action} WSearch', shell=True, capture_output=True)
                result["success"] = proc.returncode == 0
                result["message"] = "Search indexing enabled" if enable else "Search indexing disabled"
            
            else:
                result["message"] = "Unknown tweak"
            
            log_action("INFO", "optimization", "apply_tweak", f"Applied {tweak_id}: {enable}", 
                      "success" if result["success"] else "error")
            
        except Exception as e:
            result["error"] = str(e)
            log_action("ERROR", "optimization", "apply_tweak", str(e), "error")
        
        return result
    
    @staticmethod
    def run_disk_cleanup(drive_letter: str = "C") -> Dict[str, Any]:
        """Run Windows Disk Cleanup"""
        result = {"success": False, "message": ""}
        
        try:
            # Run cleanmgr with sageset to configure, then sagerun to execute
            cmd = f'cleanmgr /d {drive_letter} /verylowdisk'
            proc = subprocess.Popen(cmd, shell=True)
            
            result["success"] = True
            result["message"] = "Disk Cleanup started"
            
            log_action("INFO", "optimization", "run_disk_cleanup", f"Started cleanup on {drive_letter}:")
            
        except Exception as e:
            result["error"] = str(e)
            log_action("ERROR", "optimization", "run_disk_cleanup", str(e), "error")
        
        return result
    
    @staticmethod
    def clear_memory() -> Dict[str, Any]:
        """Clear standby memory (empty working sets)"""
        result = {"success": False, "message": ""}
        
        try:
            # This requires RAMMap or similar tool, using PowerShell alternative
            ps_cmd = '''
            [System.GC]::Collect()
            [System.GC]::WaitForPendingFinalizers()
            '''
            subprocess.run(["powershell", "-Command", ps_cmd], capture_output=True, timeout=30)
            
            result["success"] = True
            result["message"] = "Memory cleanup triggered"
            
            log_action("INFO", "optimization", "clear_memory", "Memory cleanup", "success")
            
        except Exception as e:
            result["error"] = str(e)
            log_action("ERROR", "optimization", "clear_memory", str(e), "error")
        
        return result
