"""
Advanced Cleaner Service - Duplicate files, large files, logs, uninstaller
"""
import os
import hashlib
import subprocess
import json
import platform
from pathlib import Path
from typing import Dict, Any, List, Optional
from collections import defaultdict
from backend.database import log_action

IS_WINDOWS = platform.system() == "Windows"
if IS_WINDOWS:
    import winreg


class AdvancedCleanerService:
    """Advanced cleaning utilities"""
    
    # Windows log directories
    WINDOWS_LOG_PATHS = [
        os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Logs'),
        os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Panther'),
        os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'SoftwareDistribution', 'DataStore', 'Logs'),
        os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Debug'),
        os.path.join(os.environ.get('LOCALAPPDATA', ''), 'CrashDumps'),
        os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Minidump'),
        os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'LiveKernelReports'),
    ]
    
    LOG_EXTENSIONS = ['.log', '.txt', '.etl', '.dmp', '.mdmp', '.hdmp', '.old', '.bak']
    
    @staticmethod
    def get_file_hash(filepath: str, block_size: int = 65536) -> Optional[str]:
        """Calculate MD5 hash of a file"""
        try:
            hasher = hashlib.md5()
            with open(filepath, 'rb') as f:
                for block in iter(lambda: f.read(block_size), b''):
                    hasher.update(block)
            return hasher.hexdigest()
        except (PermissionError, OSError):
            return None
    
    @staticmethod
    def scan_duplicates(path: str, min_size: int = 1024) -> Dict[str, Any]:
        """Scan for duplicate files in a directory"""
        result = {
            "success": True,
            "duplicates": [],
            "total_groups": 0,
            "total_files": 0,
            "potential_savings": 0,
            "scanned_files": 0
        }
        
        try:
            # Group files by size first (optimization)
            size_map = defaultdict(list)
            
            for root, dirs, files in os.walk(path):
                # Skip system directories
                dirs[:] = [d for d in dirs if d not in ['$Recycle.Bin', 'System Volume Information', 'Windows']]
                
                for filename in files:
                    filepath = os.path.join(root, filename)
                    try:
                        file_size = os.path.getsize(filepath)
                        if file_size >= min_size:
                            size_map[file_size].append(filepath)
                            result["scanned_files"] += 1
                    except (PermissionError, OSError):
                        continue
            
            # Find duplicates by hash for files with same size
            hash_map = defaultdict(list)
            
            for size, files in size_map.items():
                if len(files) > 1:  # Only check files with same size
                    for filepath in files:
                        file_hash = AdvancedCleanerService.get_file_hash(filepath)
                        if file_hash:
                            hash_map[(size, file_hash)].append(filepath)
            
            # Build duplicate groups
            for (size, file_hash), files in hash_map.items():
                if len(files) > 1:
                    # First file is original, rest are duplicates
                    group = {
                        "hash": file_hash,
                        "size": size,
                        "original": files[0],
                        "duplicates": files[1:],
                        "savings": size * (len(files) - 1)
                    }
                    result["duplicates"].append(group)
                    result["total_files"] += len(files) - 1
                    result["potential_savings"] += group["savings"]
            
            result["total_groups"] = len(result["duplicates"])
            log_action("INFO", "cleaner", "scan_duplicates", 
                      f"Found {result['total_groups']} duplicate groups in {path}", "success")
            
        except Exception as e:
            result["success"] = False
            result["error"] = str(e)
            log_action("ERROR", "cleaner", "scan_duplicates", str(e), "error")
        
        return result
    
    @staticmethod
    def delete_duplicates(files: List[str]) -> Dict[str, Any]:
        """Delete specified duplicate files"""
        result = {"success": True, "deleted": 0, "failed": 0, "freed_space": 0}
        
        for filepath in files:
            try:
                size = os.path.getsize(filepath)
                os.remove(filepath)
                result["deleted"] += 1
                result["freed_space"] += size
            except Exception as e:
                result["failed"] += 1
        
        log_action("INFO", "cleaner", "delete_duplicates", 
                  f"Deleted {result['deleted']} files, freed {result['freed_space']} bytes", "success")
        return result
    
    @staticmethod
    def scan_large_files(path: str, min_size_mb: int = 100, limit: int = 100) -> Dict[str, Any]:
        """Find large files in a directory"""
        result = {
            "success": True,
            "files": [],
            "total_size": 0,
            "scanned": 0
        }
        
        min_size_bytes = min_size_mb * 1024 * 1024
        large_files = []
        
        try:
            for root, dirs, files in os.walk(path):
                # Skip system directories
                dirs[:] = [d for d in dirs if d not in ['$Recycle.Bin', 'System Volume Information', 'Windows', 'Program Files', 'Program Files (x86)']]
                
                for filename in files:
                    filepath = os.path.join(root, filename)
                    try:
                        file_size = os.path.getsize(filepath)
                        result["scanned"] += 1
                        
                        if file_size >= min_size_bytes:
                            # Get file info
                            stat = os.stat(filepath)
                            large_files.append({
                                "path": filepath,
                                "name": filename,
                                "size": file_size,
                                "size_mb": round(file_size / (1024 * 1024), 2),
                                "modified": stat.st_mtime,
                                "extension": os.path.splitext(filename)[1].lower()
                            })
                    except (PermissionError, OSError):
                        continue
            
            # Sort by size descending and limit
            large_files.sort(key=lambda x: x["size"], reverse=True)
            result["files"] = large_files[:limit]
            result["total_size"] = sum(f["size"] for f in result["files"])
            
            log_action("INFO", "cleaner", "scan_large_files", 
                      f"Found {len(result['files'])} large files in {path}", "success")
            
        except Exception as e:
            result["success"] = False
            result["error"] = str(e)
            log_action("ERROR", "cleaner", "scan_large_files", str(e), "error")
        
        return result
    
    @staticmethod
    def scan_windows_logs(max_age_days: int = 30) -> Dict[str, Any]:
        """Scan for old Windows log files"""
        import time
        
        result = {
            "success": True,
            "logs": [],
            "total_size": 0,
            "total_files": 0
        }
        
        max_age_seconds = max_age_days * 24 * 60 * 60
        current_time = time.time()
        
        try:
            for log_path in AdvancedCleanerService.WINDOWS_LOG_PATHS:
                if not os.path.exists(log_path):
                    continue
                
                for root, dirs, files in os.walk(log_path):
                    for filename in files:
                        filepath = os.path.join(root, filename)
                        ext = os.path.splitext(filename)[1].lower()
                        
                        if ext in AdvancedCleanerService.LOG_EXTENSIONS:
                            try:
                                stat = os.stat(filepath)
                                file_age = current_time - stat.st_mtime
                                
                                if file_age > max_age_seconds:
                                    result["logs"].append({
                                        "path": filepath,
                                        "name": filename,
                                        "size": stat.st_size,
                                        "age_days": int(file_age / (24 * 60 * 60)),
                                        "category": os.path.basename(root)
                                    })
                                    result["total_size"] += stat.st_size
                                    result["total_files"] += 1
                            except (PermissionError, OSError):
                                continue
            
            log_action("INFO", "cleaner", "scan_windows_logs", 
                      f"Found {result['total_files']} old log files", "success")
            
        except Exception as e:
            result["success"] = False
            result["error"] = str(e)
            log_action("ERROR", "cleaner", "scan_windows_logs", str(e), "error")
        
        return result
    
    @staticmethod
    def clean_windows_logs(files: List[str]) -> Dict[str, Any]:
        """Delete specified log files"""
        result = {"success": True, "deleted": 0, "failed": 0, "freed_space": 0}
        
        for filepath in files:
            try:
                size = os.path.getsize(filepath)
                os.remove(filepath)
                result["deleted"] += 1
                result["freed_space"] += size
            except Exception as e:
                result["failed"] += 1
        
        log_action("INFO", "cleaner", "clean_windows_logs", 
                  f"Deleted {result['deleted']} log files", "success")
        return result
    
    @staticmethod
    def get_installed_programs() -> Dict[str, Any]:
        """Get list of installed programs from registry"""
        result = {
            "success": True,
            "programs": [],
            "total": 0
        }
        
        registry_paths = [
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        ]
        
        seen = set()
        
        try:
            for hkey, path in registry_paths:
                try:
                    key = winreg.OpenKey(hkey, path)
                    
                    for i in range(winreg.QueryInfoKey(key)[0]):
                        try:
                            subkey_name = winreg.EnumKey(key, i)
                            subkey = winreg.OpenKey(key, subkey_name)
                            
                            try:
                                name = winreg.QueryValueEx(subkey, "DisplayName")[0]
                                
                                # Skip duplicates
                                if name in seen:
                                    continue
                                seen.add(name)
                                
                                program = {"name": name, "key": subkey_name}
                                
                                # Get additional info
                                try:
                                    program["version"] = winreg.QueryValueEx(subkey, "DisplayVersion")[0]
                                except:
                                    program["version"] = ""
                                
                                try:
                                    program["publisher"] = winreg.QueryValueEx(subkey, "Publisher")[0]
                                except:
                                    program["publisher"] = ""
                                
                                try:
                                    program["size"] = winreg.QueryValueEx(subkey, "EstimatedSize")[0] * 1024  # KB to bytes
                                except:
                                    program["size"] = 0
                                
                                try:
                                    program["install_location"] = winreg.QueryValueEx(subkey, "InstallLocation")[0]
                                except:
                                    program["install_location"] = ""
                                
                                try:
                                    program["uninstall_string"] = winreg.QueryValueEx(subkey, "UninstallString")[0]
                                except:
                                    program["uninstall_string"] = ""
                                
                                # Skip system components without uninstall string
                                if program["uninstall_string"]:
                                    result["programs"].append(program)
                                    
                            except:
                                pass
                            finally:
                                winreg.CloseKey(subkey)
                        except:
                            continue
                    
                    winreg.CloseKey(key)
                except:
                    continue
            
            # Sort by name
            result["programs"].sort(key=lambda x: x["name"].lower())
            result["total"] = len(result["programs"])
            
            log_action("INFO", "cleaner", "get_installed_programs", 
                      f"Found {result['total']} installed programs", "success")
            
        except Exception as e:
            result["success"] = False
            result["error"] = str(e)
            log_action("ERROR", "cleaner", "get_installed_programs", str(e), "error")
        
        return result
    
    @staticmethod
    def uninstall_program(uninstall_string: str, silent: bool = False) -> Dict[str, Any]:
        """Uninstall a program"""
        result = {"success": False, "message": ""}
        
        try:
            # Parse uninstall string
            cmd = uninstall_string
            
            # Try to make it silent
            if silent:
                if "msiexec" in cmd.lower():
                    cmd = cmd.replace("/I", "/X")
                    if "/quiet" not in cmd.lower():
                        cmd += " /quiet /norestart"
                elif "/S" not in cmd and "/s" not in cmd:
                    cmd += " /S"
            
            log_action("INFO", "cleaner", "uninstall_program", f"Running: {cmd}")
            
            # Run uninstaller
            process = subprocess.Popen(
                cmd,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            # Don't wait for completion (uninstallers may show UI)
            result["success"] = True
            result["message"] = "Uninstaller started"
            
        except Exception as e:
            result["message"] = str(e)
            log_action("ERROR", "cleaner", "uninstall_program", str(e), "error")
        
        return result
    
    @staticmethod
    def find_program_residue(program_name: str, install_location: str = "") -> Dict[str, Any]:
        """Find leftover files and registry entries after uninstall"""
        result = {
            "success": True,
            "folders": [],
            "registry_keys": [],
            "total_size": 0
        }
        
        # Common residue locations
        search_paths = [
            os.environ.get('PROGRAMDATA', 'C:\\ProgramData'),
            os.environ.get('APPDATA', ''),
            os.environ.get('LOCALAPPDATA', ''),
            os.path.join(os.environ.get('USERPROFILE', ''), 'Documents'),
        ]
        
        if install_location and os.path.exists(install_location):
            search_paths.append(install_location)
        
        # Search for folders matching program name
        search_terms = program_name.lower().split()
        
        try:
            for base_path in search_paths:
                if not base_path or not os.path.exists(base_path):
                    continue
                
                try:
                    for item in os.listdir(base_path):
                        item_lower = item.lower()
                        item_path = os.path.join(base_path, item)
                        
                        # Check if folder name matches any search term
                        if any(term in item_lower for term in search_terms if len(term) > 3):
                            if os.path.isdir(item_path):
                                try:
                                    size = sum(
                                        os.path.getsize(os.path.join(root, f))
                                        for root, dirs, files in os.walk(item_path)
                                        for f in files
                                    )
                                    result["folders"].append({
                                        "path": item_path,
                                        "size": size
                                    })
                                    result["total_size"] += size
                                except:
                                    result["folders"].append({
                                        "path": item_path,
                                        "size": 0
                                    })
                except:
                    continue
            
            log_action("INFO", "cleaner", "find_program_residue", 
                      f"Found {len(result['folders'])} residue folders for {program_name}", "success")
            
        except Exception as e:
            result["success"] = False
            result["error"] = str(e)
            log_action("ERROR", "cleaner", "find_program_residue", str(e), "error")
        
        return result
    
    @staticmethod
    def clean_residue(folders: List[str]) -> Dict[str, Any]:
        """Delete residue folders"""
        import shutil
        
        result = {"success": True, "deleted": 0, "failed": 0, "freed_space": 0}
        
        for folder in folders:
            try:
                if os.path.exists(folder):
                    size = sum(
                        os.path.getsize(os.path.join(root, f))
                        for root, dirs, files in os.walk(folder)
                        for f in files
                    )
                    shutil.rmtree(folder, ignore_errors=True)
                    
                    if not os.path.exists(folder):
                        result["deleted"] += 1
                        result["freed_space"] += size
                    else:
                        result["failed"] += 1
            except Exception as e:
                result["failed"] += 1
        
        log_action("INFO", "cleaner", "clean_residue", 
                  f"Deleted {result['deleted']} residue folders", "success")
        return result
