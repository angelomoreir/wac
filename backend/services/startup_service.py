"""
Windows Startup Manager Service
"""
import os
import platform
from typing import Dict, Any, List
from datetime import datetime
from backend.database import log_action, save_startup_backup, get_startup_backups

# Windows-specific imports
IS_WINDOWS = platform.system() == "Windows"
if IS_WINDOWS:
    import winreg


class StartupService:
    """Service for managing Windows startup programs"""
    
    STARTUP_LOCATIONS = []
    
    @classmethod
    def _init_locations(cls):
        if IS_WINDOWS and not cls.STARTUP_LOCATIONS:
            cls.STARTUP_LOCATIONS = [
                (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", "HKCU\\Run"),
                (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\RunOnce", "HKCU\\RunOnce"),
                (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run", "HKLM\\Run"),
                (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\RunOnce", "HKLM\\RunOnce"),
            ]
    
    DISABLED_SUFFIX = ".disabled"
    
    @staticmethod
    def list_startup_programs() -> Dict[str, Any]:
        """List all startup programs from registry"""
        if not IS_WINDOWS:
            return {"programs": [], "count": 0, "message": "Only available on Windows"}
        
        StartupService._init_locations()
        programs = []
        
        for hkey, path, location_name in StartupService.STARTUP_LOCATIONS:
            try:
                key = winreg.OpenKey(hkey, path, 0, winreg.KEY_READ)
                try:
                    i = 0
                    while True:
                        try:
                            name, value, _ = winreg.EnumValue(key, i)
                            is_disabled = name.endswith(StartupService.DISABLED_SUFFIX)
                            display_name = name[:-len(StartupService.DISABLED_SUFFIX)] if is_disabled else name
                            
                            programs.append({
                                "name": display_name,
                                "registry_name": name,
                                "path": value,
                                "location": location_name,
                                "enabled": not is_disabled,
                                "hkey": "HKCU" if hkey == winreg.HKEY_CURRENT_USER else "HKLM"
                            })
                            i += 1
                        except OSError:
                            break
                finally:
                    winreg.CloseKey(key)
            except (WindowsError, OSError):
                continue
        
        # Also check startup folder
        startup_folder = os.path.join(os.environ.get("APPDATA", ""), 
                                       r"Microsoft\Windows\Start Menu\Programs\Startup")
        if os.path.exists(startup_folder):
            for item in os.listdir(startup_folder):
                item_path = os.path.join(startup_folder, item)
                is_disabled = item.endswith(StartupService.DISABLED_SUFFIX)
                display_name = item[:-len(StartupService.DISABLED_SUFFIX)] if is_disabled else item
                
                programs.append({
                    "name": display_name,
                    "registry_name": item,
                    "path": item_path,
                    "location": "Startup Folder",
                    "enabled": not is_disabled,
                    "hkey": "FOLDER"
                })
        
        log_action("INFO", "startup", "list_programs", f"Found {len(programs)} startup programs")
        return {"programs": programs, "count": len(programs)}
    
    @staticmethod
    def toggle_startup_program(name: str, location: str, enable: bool) -> Dict[str, Any]:
        """Enable or disable a startup program"""
        if not IS_WINDOWS:
            return {"success": False, "message": "Only available on Windows"}
        
        StartupService._init_locations()
        try:
            if location == "Startup Folder":
                return StartupService._toggle_folder_startup(name, enable)
            
            # Find the registry location
            for hkey, path, loc_name in StartupService.STARTUP_LOCATIONS:
                if loc_name == location:
                    try:
                        key = winreg.OpenKey(hkey, path, 0, winreg.KEY_ALL_ACCESS)
                        try:
                            # Get current value
                            current_name = name if enable else name + StartupService.DISABLED_SUFFIX
                            old_name = name + StartupService.DISABLED_SUFFIX if enable else name
                            
                            try:
                                value, vtype = winreg.QueryValueEx(key, old_name)
                                winreg.DeleteValue(key, old_name)
                                winreg.SetValueEx(key, current_name, 0, vtype, value)
                                
                                action = "enabled" if enable else "disabled"
                                log_action("INFO", "startup", "toggle_program", 
                                          f"{action} startup program: {name}")
                                
                                return {
                                    "success": True,
                                    "message": f"Startup program '{name}' {action}",
                                    "name": name,
                                    "enabled": enable
                                }
                            except WindowsError:
                                return {"success": False, "message": f"Program '{name}' not found"}
                        finally:
                            winreg.CloseKey(key)
                    except WindowsError as e:
                        return {"success": False, "message": f"Access denied: {str(e)}"}
            
            return {"success": False, "message": "Location not found"}
            
        except Exception as e:
            log_action("ERROR", "startup", "toggle_program", str(e), "error")
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def _toggle_folder_startup(name: str, enable: bool) -> Dict[str, Any]:
        """Toggle startup item in startup folder"""
        startup_folder = os.path.join(os.environ.get("APPDATA", ""), 
                                       r"Microsoft\Windows\Start Menu\Programs\Startup")
        
        if enable:
            old_path = os.path.join(startup_folder, name + StartupService.DISABLED_SUFFIX)
            new_path = os.path.join(startup_folder, name)
        else:
            old_path = os.path.join(startup_folder, name)
            new_path = os.path.join(startup_folder, name + StartupService.DISABLED_SUFFIX)
        
        try:
            if os.path.exists(old_path):
                os.rename(old_path, new_path)
                action = "enabled" if enable else "disabled"
                return {"success": True, "message": f"Startup item '{name}' {action}"}
            return {"success": False, "message": "Item not found"}
        except Exception as e:
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def backup_startup_entries(backup_name: str = None) -> Dict[str, Any]:
        """Backup all startup entries"""
        try:
            if not backup_name:
                backup_name = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            programs = StartupService.list_startup_programs()["programs"]
            
            for prog in programs:
                save_startup_backup(
                    name=prog["name"],
                    path=prog["path"],
                    location=prog["location"],
                    enabled=prog["enabled"],
                    backup_name=backup_name
                )
            
            log_action("INFO", "startup", "backup_entries", 
                      f"Backed up {len(programs)} entries as '{backup_name}'")
            
            return {
                "success": True,
                "backup_name": backup_name,
                "entries_count": len(programs),
                "message": f"Backed up {len(programs)} startup entries"
            }
            
        except Exception as e:
            log_action("ERROR", "startup", "backup_entries", str(e), "error")
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def get_backups() -> Dict[str, Any]:
        """Get list of startup backups"""
        try:
            backups = get_startup_backups()
            # Group by backup_name
            grouped = {}
            for b in backups:
                name = b.get("backup_name", "unknown")
                if name not in grouped:
                    grouped[name] = {
                        "name": name,
                        "timestamp": b.get("timestamp"),
                        "entries": []
                    }
                grouped[name]["entries"].append(b)
            
            return {"backups": list(grouped.values())}
        except Exception as e:
            return {"backups": [], "error": str(e)}
    
    @staticmethod
    def add_startup_program(name: str, path: str, current_user: bool = True) -> Dict[str, Any]:
        """Add a new startup program"""
        if not IS_WINDOWS:
            return {"success": False, "message": "Only available on Windows"}
        
        try:
            hkey = winreg.HKEY_CURRENT_USER if current_user else winreg.HKEY_LOCAL_MACHINE
            reg_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
            
            key = winreg.OpenKey(hkey, reg_path, 0, winreg.KEY_ALL_ACCESS)
            try:
                winreg.SetValueEx(key, name, 0, winreg.REG_SZ, path)
                log_action("INFO", "startup", "add_program", f"Added startup program: {name}")
                return {"success": True, "message": f"Added '{name}' to startup"}
            finally:
                winreg.CloseKey(key)
                
        except Exception as e:
            log_action("ERROR", "startup", "add_program", str(e), "error")
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def remove_startup_program(name: str, location: str) -> Dict[str, Any]:
        """Remove a startup program"""
        if not IS_WINDOWS:
            return {"success": False, "message": "Only available on Windows"}
        
        StartupService._init_locations()
        try:
            if location == "Startup Folder":
                startup_folder = os.path.join(os.environ.get("APPDATA", ""), 
                                               r"Microsoft\Windows\Start Menu\Programs\Startup")
                for suffix in ["", StartupService.DISABLED_SUFFIX]:
                    path = os.path.join(startup_folder, name + suffix)
                    if os.path.exists(path):
                        os.remove(path)
                        log_action("INFO", "startup", "remove_program", f"Removed: {name}")
                        return {"success": True, "message": f"Removed '{name}'"}
                return {"success": False, "message": "Item not found"}
            
            for hkey, path, loc_name in StartupService.STARTUP_LOCATIONS:
                if loc_name == location:
                    try:
                        key = winreg.OpenKey(hkey, path, 0, winreg.KEY_ALL_ACCESS)
                        try:
                            for suffix in ["", StartupService.DISABLED_SUFFIX]:
                                try:
                                    winreg.DeleteValue(key, name + suffix)
                                    log_action("INFO", "startup", "remove_program", f"Removed: {name}")
                                    return {"success": True, "message": f"Removed '{name}'"}
                                except WindowsError:
                                    continue
                        finally:
                            winreg.CloseKey(key)
                    except WindowsError:
                        continue
            
            return {"success": False, "message": "Program not found"}
            
        except Exception as e:
            log_action("ERROR", "startup", "remove_program", str(e), "error")
            return {"success": False, "message": str(e)}
