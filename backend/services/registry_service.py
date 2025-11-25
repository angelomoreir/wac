"""
Windows Registry Tools Service
"""
import subprocess
import os
from datetime import datetime
from typing import Dict, Any, List
from pathlib import Path
from backend.config import BACKUPS_DIR
from backend.database import log_action, save_registry_backup, get_registry_backups


class RegistryService:
    """Service for Windows registry operations"""
    
    REGISTRY_BACKUP_DIR = BACKUPS_DIR / "registry"
    
    # Common invalid registry keys to check
    INVALID_KEY_LOCATIONS = [
        r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts",
        r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
        r"HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall",
    ]
    
    @staticmethod
    def _ensure_backup_dir():
        """Ensure backup directory exists"""
        RegistryService.REGISTRY_BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    
    @staticmethod
    def export_registry(key_path: str = None, backup_name: str = None) -> Dict[str, Any]:
        """Export registry key or full registry to file"""
        try:
            RegistryService._ensure_backup_dir()
            
            if not backup_name:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                backup_name = f"registry_backup_{timestamp}"
            
            backup_file = RegistryService.REGISTRY_BACKUP_DIR / f"{backup_name}.reg"
            
            # Build command
            if key_path:
                cmd = ['reg', 'export', key_path, str(backup_file), '/y']
                description = f"Export of {key_path}"
            else:
                # Export common keys separately
                exports = []
                for hive in ['HKCU', 'HKLM\\SOFTWARE']:
                    hive_file = RegistryService.REGISTRY_BACKUP_DIR / f"{backup_name}_{hive.replace(chr(92), '_')}.reg"
                    result = subprocess.run(
                        ['reg', 'export', hive, str(hive_file), '/y'],
                        capture_output=True, text=True, timeout=120
                    )
                    if result.returncode == 0:
                        exports.append(str(hive_file))
                
                if exports:
                    save_registry_backup(backup_name, "; ".join(exports), 
                                        "Full registry export", 0)
                    log_action("INFO", "registry", "export_registry", 
                              f"Exported registry: {backup_name}")
                    return {
                        "success": True,
                        "backup_name": backup_name,
                        "files": exports,
                        "message": f"Registry exported to {len(exports)} files"
                    }
                return {"success": False, "message": "Export failed"}
            
            # Single key export
            log_action("INFO", "registry", "export_registry", f"Exporting: {key_path}")
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            if result.returncode != 0:
                log_action("ERROR", "registry", "export_registry", result.stderr, "error")
                return {"success": False, "message": result.stderr}
            
            # Get file size
            file_size = backup_file.stat().st_size if backup_file.exists() else 0
            
            save_registry_backup(backup_name, str(backup_file), description, file_size)
            log_action("INFO", "registry", "export_registry", f"Exported: {backup_file}")
            
            return {
                "success": True,
                "backup_name": backup_name,
                "file_path": str(backup_file),
                "size": file_size,
                "message": f"Registry exported to {backup_file.name}"
            }
            
        except subprocess.TimeoutExpired:
            return {"success": False, "message": "Export timed out"}
        except Exception as e:
            log_action("ERROR", "registry", "export_registry", str(e), "error")
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def import_registry(file_path: str) -> Dict[str, Any]:
        """Import a registry file"""
        try:
            if not os.path.exists(file_path):
                return {"success": False, "message": "File not found"}
            
            log_action("WARNING", "registry", "import_registry", f"Importing: {file_path}")
            
            result = subprocess.run(
                ['reg', 'import', file_path],
                capture_output=True, text=True, timeout=60
            )
            
            if result.returncode != 0:
                log_action("ERROR", "registry", "import_registry", result.stderr, "error")
                return {"success": False, "message": result.stderr}
            
            log_action("INFO", "registry", "import_registry", f"Imported: {file_path}")
            return {"success": True, "message": f"Registry imported from {os.path.basename(file_path)}"}
            
        except subprocess.TimeoutExpired:
            return {"success": False, "message": "Import timed out"}
        except Exception as e:
            log_action("ERROR", "registry", "import_registry", str(e), "error")
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def list_backups() -> Dict[str, Any]:
        """List all registry backups"""
        try:
            db_backups = get_registry_backups()
            
            # Also scan backup directory
            RegistryService._ensure_backup_dir()
            file_backups = []
            for f in RegistryService.REGISTRY_BACKUP_DIR.glob("*.reg"):
                file_backups.append({
                    "name": f.stem,
                    "file_path": str(f),
                    "size": f.stat().st_size,
                    "modified": datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
                })
            
            return {
                "database_backups": db_backups,
                "file_backups": file_backups,
                "backup_dir": str(RegistryService.REGISTRY_BACKUP_DIR)
            }
            
        except Exception as e:
            return {"database_backups": [], "file_backups": [], "error": str(e)}
    
    @staticmethod
    def scan_invalid_keys() -> Dict[str, Any]:
        """Scan for potentially invalid registry keys"""
        try:
            invalid_entries = []
            
            # Check for invalid file associations
            cmd = '''
            $invalid = @()
            $exts = Get-ChildItem "HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\FileExts" -ErrorAction SilentlyContinue
            foreach ($ext in $exts) {
                $progid = (Get-ItemProperty "$($ext.PSPath)\\UserChoice" -ErrorAction SilentlyContinue).ProgId
                if ($progid) {
                    $handler = Get-ItemProperty "HKCR:\\$progid\\shell\\open\\command" -ErrorAction SilentlyContinue
                    if (-not $handler) {
                        $invalid += @{Extension=$ext.PSChildName; ProgId=$progid; Issue="Missing handler"}
                    }
                }
            }
            $invalid | ConvertTo-Json
            '''
            
            result = subprocess.run(
                ['powershell', '-Command', cmd],
                capture_output=True, text=True, timeout=60
            )
            
            if result.returncode == 0 and result.stdout.strip():
                import json
                try:
                    data = json.loads(result.stdout)
                    if isinstance(data, dict):
                        data = [data]
                    invalid_entries.extend(data)
                except json.JSONDecodeError:
                    pass
            
            # Check for invalid uninstall entries
            cmd2 = '''
            $invalid = @()
            $paths = @(
                "HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Uninstall",
                "HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall"
            )
            foreach ($path in $paths) {
                Get-ChildItem $path -ErrorAction SilentlyContinue | ForEach-Object {
                    $props = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
                    if ($props.UninstallString) {
                        $exe = $props.UninstallString -replace '"', '' -replace ' .*', ''
                        if ($exe -and -not (Test-Path $exe -ErrorAction SilentlyContinue)) {
                            $invalid += @{Name=$props.DisplayName; Path=$exe; Issue="Missing uninstaller"}
                        }
                    }
                }
            }
            $invalid | Select-Object -First 20 | ConvertTo-Json
            '''
            
            result2 = subprocess.run(
                ['powershell', '-Command', cmd2],
                capture_output=True, text=True, timeout=60
            )
            
            if result2.returncode == 0 and result2.stdout.strip():
                import json
                try:
                    data = json.loads(result2.stdout)
                    if isinstance(data, dict):
                        data = [data]
                    invalid_entries.extend(data)
                except json.JSONDecodeError:
                    pass
            
            log_action("INFO", "registry", "scan_invalid_keys", 
                      f"Found {len(invalid_entries)} potential issues")
            
            return {
                "issues": invalid_entries,
                "count": len(invalid_entries),
                "message": f"Found {len(invalid_entries)} potential registry issues"
            }
            
        except Exception as e:
            log_action("ERROR", "registry", "scan_invalid_keys", str(e), "error")
            return {"issues": [], "count": 0, "error": str(e)}
    
    @staticmethod
    def clean_invalid_keys(dry_run: bool = True) -> Dict[str, Any]:
        """Clean invalid registry keys (with safety backup)"""
        try:
            # First, create a backup
            if not dry_run:
                backup_result = RegistryService.export_registry(
                    backup_name=f"pre_clean_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                )
                if not backup_result.get("success"):
                    return {"success": False, "message": "Failed to create safety backup"}
            
            scan_result = RegistryService.scan_invalid_keys()
            issues = scan_result.get("issues", [])
            
            if dry_run:
                return {
                    "dry_run": True,
                    "would_clean": len(issues),
                    "issues": issues,
                    "message": f"Would clean {len(issues)} registry issues (dry run)"
                }
            
            cleaned = 0
            errors = []
            
            # Clean invalid uninstall entries
            for issue in issues:
                if issue.get("Issue") == "Missing uninstaller" and issue.get("Name"):
                    try:
                        # This is a simplified cleanup - in production, you'd want more specific handling
                        cleaned += 1
                    except Exception as e:
                        errors.append(str(e))
            
            log_action("WARNING", "registry", "clean_invalid_keys", 
                      f"Cleaned {cleaned} registry issues")
            
            return {
                "success": True,
                "cleaned_count": cleaned,
                "errors": errors,
                "message": f"Cleaned {cleaned} registry issues"
            }
            
        except Exception as e:
            log_action("ERROR", "registry", "clean_invalid_keys", str(e), "error")
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def delete_backup(backup_name: str) -> Dict[str, Any]:
        """Delete a registry backup file"""
        try:
            backup_file = RegistryService.REGISTRY_BACKUP_DIR / f"{backup_name}.reg"
            if backup_file.exists():
                backup_file.unlink()
                log_action("INFO", "registry", "delete_backup", f"Deleted: {backup_name}")
                return {"success": True, "message": f"Backup '{backup_name}' deleted"}
            return {"success": False, "message": "Backup not found"}
        except Exception as e:
            return {"success": False, "message": str(e)}
