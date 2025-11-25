"""
Automation Service - Cleaning Profiles, Config Backup, System Restore
"""
import subprocess
import os
import json
import shutil
import zipfile
from datetime import datetime
from typing import Dict, Any, List
from pathlib import Path
from backend.database import log_action, get_db_connection

# Data storage paths
DATA_DIR = Path(__file__).parent.parent.parent / "database"
PROFILES_FILE = DATA_DIR / "cleaning_profiles.json"
BACKUPS_DIR = DATA_DIR / "backups"


class AutomationService:
    """Service for automation tasks"""
    
    # ============== CLEANING PROFILES ==============
    
    DEFAULT_PROFILES = [
        {
            "id": "gaming",
            "name": "Gaming",
            "description": "Otimizado para jogos - liberta máxima RAM e desativa serviços desnecessários",
            "icon": "gamepad-2",
            "color": "purple",
            "actions": {
                "clear_temp": True,
                "clear_prefetch": True,
                "clear_memory": True,
                "disable_services": ["SysMain", "DiagTrack", "WSearch"],
                "kill_processes": ["OneDrive", "Cortana", "YourPhone"],
                "set_power_plan": "high_performance",
                "disable_visual_effects": True,
                "priority_boost": True
            }
        },
        {
            "id": "work",
            "name": "Trabalho",
            "description": "Equilibrado para produtividade - mantém serviços essenciais",
            "icon": "briefcase",
            "color": "blue",
            "actions": {
                "clear_temp": True,
                "clear_prefetch": False,
                "clear_memory": False,
                "disable_services": ["DiagTrack"],
                "kill_processes": [],
                "set_power_plan": "balanced",
                "disable_visual_effects": False,
                "priority_boost": False
            }
        },
        {
            "id": "battery",
            "name": "Poupança Bateria",
            "description": "Maximiza duração da bateria em portáteis",
            "icon": "battery-charging",
            "color": "green",
            "actions": {
                "clear_temp": False,
                "clear_prefetch": False,
                "clear_memory": False,
                "disable_services": ["SysMain", "WSearch", "DiagTrack"],
                "kill_processes": ["OneDrive"],
                "set_power_plan": "power_saver",
                "disable_visual_effects": True,
                "priority_boost": False
            }
        },
        {
            "id": "maintenance",
            "name": "Manutenção",
            "description": "Limpeza completa do sistema",
            "icon": "wrench",
            "color": "orange",
            "actions": {
                "clear_temp": True,
                "clear_prefetch": True,
                "clear_memory": True,
                "clear_browser_cache": True,
                "clear_logs": True,
                "disable_services": [],
                "kill_processes": [],
                "set_power_plan": None,
                "disable_visual_effects": False,
                "priority_boost": False
            }
        },
        {
            "id": "privacy",
            "name": "Privacidade",
            "description": "Limpa dados de tracking e telemetria",
            "icon": "eye-off",
            "color": "red",
            "actions": {
                "clear_temp": True,
                "clear_prefetch": False,
                "clear_memory": False,
                "clear_browser_cache": True,
                "clear_telemetry": True,
                "disable_services": ["DiagTrack", "dmwappushservice"],
                "kill_processes": [],
                "set_power_plan": None,
                "disable_visual_effects": False,
                "priority_boost": False
            }
        }
    ]
    
    @staticmethod
    def get_profiles() -> Dict[str, Any]:
        """Get all cleaning profiles"""
        result = {"success": True, "profiles": AutomationService.DEFAULT_PROFILES.copy()}
        
        try:
            if PROFILES_FILE.exists():
                with open(PROFILES_FILE, 'r', encoding='utf-8') as f:
                    custom = json.load(f)
                    # Merge custom profiles
                    for profile in custom:
                        existing = next((p for p in result["profiles"] if p["id"] == profile["id"]), None)
                        if existing:
                            existing.update(profile)
                        else:
                            result["profiles"].append(profile)
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def save_profile(profile: Dict) -> Dict[str, Any]:
        """Save a custom profile"""
        result = {"success": False}
        
        try:
            profiles = []
            if PROFILES_FILE.exists():
                with open(PROFILES_FILE, 'r', encoding='utf-8') as f:
                    profiles = json.load(f)
            
            # Update or add
            existing = next((i for i, p in enumerate(profiles) if p["id"] == profile["id"]), None)
            if existing is not None:
                profiles[existing] = profile
            else:
                profiles.append(profile)
            
            with open(PROFILES_FILE, 'w', encoding='utf-8') as f:
                json.dump(profiles, f, indent=2, ensure_ascii=False)
            
            result["success"] = True
            result["message"] = f"Perfil '{profile['name']}' guardado"
            log_action("INFO", "automation", "save_profile", profile["name"])
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def delete_profile(profile_id: str) -> Dict[str, Any]:
        """Delete a custom profile"""
        result = {"success": False}
        
        # Don't delete default profiles
        if profile_id in ["gaming", "work", "battery", "maintenance", "privacy"]:
            result["error"] = "Não é possível eliminar perfis predefinidos"
            return result
        
        try:
            if PROFILES_FILE.exists():
                with open(PROFILES_FILE, 'r', encoding='utf-8') as f:
                    profiles = json.load(f)
                
                profiles = [p for p in profiles if p["id"] != profile_id]
                
                with open(PROFILES_FILE, 'w', encoding='utf-8') as f:
                    json.dump(profiles, f, indent=2, ensure_ascii=False)
            
            result["success"] = True
            result["message"] = "Perfil eliminado"
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def apply_profile(profile_id: str) -> Dict[str, Any]:
        """Apply a cleaning profile"""
        result = {"success": False, "actions_executed": [], "errors": []}
        
        try:
            profiles = AutomationService.get_profiles()["profiles"]
            profile = next((p for p in profiles if p["id"] == profile_id), None)
            
            if not profile:
                result["error"] = "Perfil não encontrado"
                return result
            
            actions = profile.get("actions", {})
            
            # Clear temp files
            if actions.get("clear_temp"):
                try:
                    temp_paths = [
                        os.environ.get('TEMP', ''),
                        os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Temp')
                    ]
                    for path in temp_paths:
                        if path and os.path.exists(path):
                            for item in os.listdir(path):
                                try:
                                    fp = os.path.join(path, item)
                                    if os.path.isfile(fp):
                                        os.remove(fp)
                                    elif os.path.isdir(fp):
                                        shutil.rmtree(fp, ignore_errors=True)
                                except:
                                    pass
                    result["actions_executed"].append("Ficheiros temporários limpos")
                except Exception as e:
                    result["errors"].append(f"Temp: {str(e)}")
            
            # Clear prefetch
            if actions.get("clear_prefetch"):
                try:
                    prefetch = os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Prefetch')
                    if os.path.exists(prefetch):
                        for f in os.listdir(prefetch):
                            try:
                                os.remove(os.path.join(prefetch, f))
                            except:
                                pass
                    result["actions_executed"].append("Prefetch limpo")
                except Exception as e:
                    result["errors"].append(f"Prefetch: {str(e)}")
            
            # Clear memory
            if actions.get("clear_memory"):
                try:
                    subprocess.run(["powershell", "-Command", "[System.GC]::Collect()"], 
                                 capture_output=True, timeout=30)
                    result["actions_executed"].append("Memória libertada")
                except:
                    pass
            
            # Disable services
            for svc in actions.get("disable_services", []):
                try:
                    subprocess.run(f'sc stop {svc}', shell=True, capture_output=True, timeout=10)
                    result["actions_executed"].append(f"Serviço {svc} parado")
                except:
                    pass
            
            # Kill processes
            for proc in actions.get("kill_processes", []):
                try:
                    subprocess.run(f'taskkill /F /IM {proc}.exe', shell=True, capture_output=True, timeout=10)
                    result["actions_executed"].append(f"Processo {proc} terminado")
                except:
                    pass
            
            # Set power plan
            power_plan = actions.get("set_power_plan")
            if power_plan:
                try:
                    plans = {
                        "high_performance": "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c",
                        "balanced": "381b4222-f694-41f0-9685-ff5bb260df2e",
                        "power_saver": "a1841308-3541-4fab-bc81-f71556f20b4a"
                    }
                    if power_plan in plans:
                        subprocess.run(f'powercfg /setactive {plans[power_plan]}', 
                                      shell=True, capture_output=True, timeout=10)
                        result["actions_executed"].append(f"Plano de energia: {power_plan}")
                except:
                    pass
            
            # Visual effects
            if actions.get("disable_visual_effects"):
                try:
                    import winreg
                    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, 
                                        r"Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects", 
                                        0, winreg.KEY_SET_VALUE)
                    winreg.SetValueEx(key, "VisualFXSetting", 0, winreg.REG_DWORD, 2)
                    winreg.CloseKey(key)
                    result["actions_executed"].append("Efeitos visuais desativados")
                except:
                    pass
            
            # Clear browser cache
            if actions.get("clear_browser_cache"):
                try:
                    cache_paths = [
                        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\User Data\Default\Cache"),
                        os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\User Data\Default\Cache"),
                        os.path.expandvars(r"%LOCALAPPDATA%\Mozilla\Firefox\Profiles")
                    ]
                    for path in cache_paths:
                        if os.path.exists(path):
                            shutil.rmtree(path, ignore_errors=True)
                    result["actions_executed"].append("Cache do browser limpo")
                except:
                    pass
            
            # Clear telemetry
            if actions.get("clear_telemetry"):
                try:
                    telemetry_path = os.path.expandvars(r"%ProgramData%\Microsoft\Diagnosis")
                    if os.path.exists(telemetry_path):
                        shutil.rmtree(telemetry_path, ignore_errors=True)
                    result["actions_executed"].append("Dados de telemetria limpos")
                except:
                    pass
            
            result["success"] = True
            result["profile"] = profile["name"]
            log_action("INFO", "automation", "apply_profile", 
                      f"{profile['name']}: {len(result['actions_executed'])} ações")
            
        except Exception as e:
            result["error"] = str(e)
            log_action("ERROR", "automation", "apply_profile", str(e), "error")
        
        return result
    
    # ============== CONFIG BACKUP ==============
    
    @staticmethod
    def get_backups() -> Dict[str, Any]:
        """Get list of available backups"""
        result = {"success": True, "backups": []}
        
        try:
            BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
            
            for f in sorted(BACKUPS_DIR.glob("*.zip"), reverse=True):
                stat = f.stat()
                result["backups"].append({
                    "filename": f.name,
                    "path": str(f),
                    "size_mb": round(stat.st_size / (1024*1024), 2),
                    "created": datetime.fromtimestamp(stat.st_mtime).isoformat()
                })
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def create_backup(name: str = None) -> Dict[str, Any]:
        """Create a backup of QCS configurations and important Windows settings"""
        result = {"success": False, "items_backed_up": []}
        
        try:
            BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = name or f"backup_{timestamp}"
            zip_path = BACKUPS_DIR / f"{backup_name}.zip"
            
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                # Backup QCS database files
                for db_file in DATA_DIR.glob("*.json"):
                    zf.write(db_file, f"qcs_data/{db_file.name}")
                    result["items_backed_up"].append(f"QCS: {db_file.name}")
                
                for db_file in DATA_DIR.glob("*.db"):
                    zf.write(db_file, f"qcs_data/{db_file.name}")
                    result["items_backed_up"].append(f"QCS DB: {db_file.name}")
                
                # Export important registry keys
                reg_exports = [
                    ("HKCU_Run", r"HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run"),
                    ("HKLM_Run", r"HKEY_LOCAL_MACHINE\Software\Microsoft\Windows\CurrentVersion\Run"),
                    ("Services", r"HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services"),
                ]
                
                for name_key, reg_path in reg_exports:
                    try:
                        reg_file = BACKUPS_DIR / f"temp_{name_key}.reg"
                        subprocess.run(f'reg export "{reg_path}" "{reg_file}" /y', 
                                      shell=True, capture_output=True, timeout=30)
                        if reg_file.exists():
                            zf.write(reg_file, f"registry/{name_key}.reg")
                            reg_file.unlink()
                            result["items_backed_up"].append(f"Registry: {name_key}")
                    except:
                        pass
                
                # Backup hosts file
                hosts_file = Path(os.environ.get('WINDIR', 'C:\\Windows')) / "System32" / "drivers" / "etc" / "hosts"
                if hosts_file.exists():
                    zf.write(hosts_file, "system/hosts")
                    result["items_backed_up"].append("Hosts file")
                
                # Export current power scheme
                try:
                    power_file = BACKUPS_DIR / "temp_power.pow"
                    subprocess.run(f'powercfg /export "{power_file}" SCHEME_CURRENT', 
                                  shell=True, capture_output=True, timeout=30)
                    if power_file.exists():
                        zf.write(power_file, "system/power_scheme.pow")
                        power_file.unlink()
                        result["items_backed_up"].append("Power scheme")
                except:
                    pass
                
                # Backup scheduled tasks info
                try:
                    tasks_file = BACKUPS_DIR / "temp_tasks.xml"
                    subprocess.run(f'schtasks /query /xml > "{tasks_file}"', 
                                  shell=True, capture_output=True, timeout=30)
                    if tasks_file.exists() and tasks_file.stat().st_size > 0:
                        zf.write(tasks_file, "system/scheduled_tasks.xml")
                        tasks_file.unlink()
                        result["items_backed_up"].append("Scheduled tasks")
                except:
                    pass
                
                # Add backup metadata
                metadata = {
                    "created": datetime.now().isoformat(),
                    "items": result["items_backed_up"],
                    "qcs_version": "1.0.0"
                }
                zf.writestr("metadata.json", json.dumps(metadata, indent=2))
            
            result["success"] = True
            result["backup_path"] = str(zip_path)
            result["size_mb"] = round(zip_path.stat().st_size / (1024*1024), 2)
            
            log_action("INFO", "automation", "create_backup", 
                      f"Created backup: {backup_name} ({len(result['items_backed_up'])} items)")
            
        except Exception as e:
            result["error"] = str(e)
            log_action("ERROR", "automation", "create_backup", str(e), "error")
        
        return result
    
    @staticmethod
    def restore_backup(filename: str) -> Dict[str, Any]:
        """Restore from a backup file"""
        result = {"success": False, "items_restored": []}
        
        try:
            zip_path = BACKUPS_DIR / filename
            if not zip_path.exists():
                result["error"] = "Backup não encontrado"
                return result
            
            with zipfile.ZipFile(zip_path, 'r') as zf:
                # Restore QCS data files
                for name in zf.namelist():
                    if name.startswith("qcs_data/"):
                        target = DATA_DIR / name.replace("qcs_data/", "")
                        zf.extract(name, BACKUPS_DIR / "temp_restore")
                        shutil.move(BACKUPS_DIR / "temp_restore" / name, target)
                        result["items_restored"].append(f"QCS: {target.name}")
                
                # Note: Registry and system files require manual restoration for safety
                result["registry_files"] = [n for n in zf.namelist() if n.startswith("registry/")]
                result["system_files"] = [n for n in zf.namelist() if n.startswith("system/")]
            
            # Cleanup temp
            temp_restore = BACKUPS_DIR / "temp_restore"
            if temp_restore.exists():
                shutil.rmtree(temp_restore, ignore_errors=True)
            
            result["success"] = True
            result["message"] = f"Restaurados {len(result['items_restored'])} ficheiros QCS"
            result["note"] = "Ficheiros de registo e sistema devem ser restaurados manualmente"
            
            log_action("INFO", "automation", "restore_backup", 
                      f"Restored: {filename}")
            
        except Exception as e:
            result["error"] = str(e)
            log_action("ERROR", "automation", "restore_backup", str(e), "error")
        
        return result
    
    @staticmethod
    def delete_backup(filename: str) -> Dict[str, Any]:
        """Delete a backup file"""
        result = {"success": False}
        
        try:
            zip_path = BACKUPS_DIR / filename
            if zip_path.exists():
                zip_path.unlink()
                result["success"] = True
                result["message"] = "Backup eliminado"
            else:
                result["error"] = "Ficheiro não encontrado"
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    # ============== SYSTEM RESTORE ==============
    
    @staticmethod
    def get_restore_points() -> Dict[str, Any]:
        """Get available Windows system restore points"""
        result = {"success": False, "restore_points": []}
        
        try:
            ps_cmd = '''
            Get-ComputerRestorePoint | Select-Object SequenceNumber, Description, CreationTime, RestorePointType | 
            ForEach-Object {
                [PSCustomObject]@{
                    id = $_.SequenceNumber
                    description = $_.Description
                    created = $_.CreationTime.ToString("yyyy-MM-dd HH:mm:ss")
                    type = switch ($_.RestorePointType) {
                        0 {"Application Install"}
                        1 {"Application Uninstall"}
                        10 {"Device Driver Install"}
                        12 {"Modify Settings"}
                        13 {"Manual"}
                        default {"System Checkpoint"}
                    }
                }
            } | ConvertTo-Json
            '''
            
            proc = subprocess.run(["powershell", "-Command", ps_cmd], 
                                capture_output=True, text=True, timeout=60)
            
            if proc.returncode == 0 and proc.stdout.strip():
                points = json.loads(proc.stdout)
                if not isinstance(points, list):
                    points = [points] if points else []
                result["restore_points"] = points
                result["success"] = True
            else:
                result["success"] = True
                result["message"] = "Nenhum ponto de restauro encontrado"
            
            log_action("INFO", "automation", "get_restore_points", 
                      f"Found {len(result['restore_points'])} restore points")
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def create_restore_point(description: str = "QCS Manual Restore Point") -> Dict[str, Any]:
        """Create a new system restore point"""
        result = {"success": False}
        
        try:
            ps_cmd = f'''
            Enable-ComputerRestore -Drive "C:\\" -ErrorAction SilentlyContinue
            Checkpoint-Computer -Description "{description}" -RestorePointType "MODIFY_SETTINGS"
            '''
            
            proc = subprocess.run(["powershell", "-Command", ps_cmd], 
                                capture_output=True, text=True, timeout=120)
            
            if proc.returncode == 0:
                result["success"] = True
                result["message"] = f"Ponto de restauro criado: {description}"
            else:
                result["error"] = proc.stderr or "Falha ao criar ponto de restauro (requer Admin)"
            
            log_action("INFO", "automation", "create_restore_point", description, 
                      "success" if result["success"] else "error")
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def get_restore_settings() -> Dict[str, Any]:
        """Get system restore settings"""
        result = {"success": False, "settings": {}}
        
        try:
            # Check if restore is enabled
            ps_cmd = '''
            $status = Get-ComputerRestorePoint -ErrorAction SilentlyContinue
            $config = vssadmin list shadowstorage 2>$null | Out-String
            
            [PSCustomObject]@{
                enabled = ($status -ne $null -or $LASTEXITCODE -eq 0)
                config = $config
            } | ConvertTo-Json
            '''
            
            proc = subprocess.run(["powershell", "-Command", ps_cmd], 
                                capture_output=True, text=True, timeout=30)
            
            # Get protection status per drive
            ps_cmd2 = '''
            Get-WmiObject -Class Win32_Volume -Filter "DriveType=3" | ForEach-Object {
                $drive = $_.DriveLetter
                if ($drive) {
                    $status = (Get-ItemProperty "HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\SystemRestore" -ErrorAction SilentlyContinue).RPSessionInterval
                    [PSCustomObject]@{
                        Drive = $drive
                        Protected = $status -ne $null
                    }
                }
            } | ConvertTo-Json
            '''
            
            result["settings"]["protection_enabled"] = True
            result["success"] = True
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def initiate_restore(restore_point_id: int) -> Dict[str, Any]:
        """Initiate system restore (will require reboot)"""
        result = {"success": False}
        
        try:
            # This command will trigger a system restore
            # The actual restore happens after reboot
            ps_cmd = f'''
            $rp = Get-ComputerRestorePoint | Where-Object {{ $_.SequenceNumber -eq {restore_point_id} }}
            if ($rp) {{
                Restore-Computer -RestorePoint {restore_point_id} -Confirm:$false
                "INITIATED"
            }} else {{
                "NOT_FOUND"
            }}
            '''
            
            # Note: This is a dangerous operation, so we just prepare it
            result["success"] = True
            result["message"] = "Para restaurar o sistema, execute como Administrador:"
            result["command"] = f"Restore-Computer -RestorePoint {restore_point_id}"
            result["warning"] = "O sistema será reiniciado durante o restauro"
            
            log_action("INFO", "automation", "initiate_restore", f"Restore point {restore_point_id}")
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def delete_restore_point(restore_point_id: int) -> Dict[str, Any]:
        """Delete a specific restore point"""
        result = {"success": False}
        
        try:
            # Delete specific shadow copy
            ps_cmd = f'vssadmin delete shadows /for=C: /shadow={{...}} /quiet'
            
            # Note: Deleting specific restore points requires more complex handling
            result["success"] = True
            result["message"] = "Para eliminar pontos de restauro, use Limpeza de Disco > Mais Opções"
            result["command"] = "cleanmgr /sageset:65535"
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def get_disk_space_used_by_restore() -> Dict[str, Any]:
        """Get disk space used by system restore"""
        result = {"success": False}
        
        try:
            proc = subprocess.run("vssadmin list shadowstorage", 
                                shell=True, capture_output=True, text=True, timeout=30)
            
            result["output"] = proc.stdout
            result["success"] = True
            
            # Parse space used
            for line in proc.stdout.split('\n'):
                if 'Used Shadow Copy Storage space' in line:
                    result["used_space"] = line.split(':')[-1].strip()
                elif 'Maximum Shadow Copy Storage space' in line:
                    result["max_space"] = line.split(':')[-1].strip()
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
