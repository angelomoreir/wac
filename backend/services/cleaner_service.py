"""
System cleaner service for Windows
"""
import os
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List
from backend.database import log_action, save_cleanup_history


class CleanerService:
    """Service for system cleaning operations"""
    
    TEMP_LOCATIONS = [
        os.environ.get("TEMP", "C:\\Windows\\Temp"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Temp"),
        "C:\\Windows\\Temp",
    ]
    
    BROWSER_CACHES = {
        "chrome": [
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "Google\\Chrome\\User Data\\Default\\Cache"),
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "Google\\Chrome\\User Data\\Default\\Code Cache"),
        ],
        "edge": [
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft\\Edge\\User Data\\Default\\Cache"),
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft\\Edge\\User Data\\Default\\Code Cache"),
        ],
        "firefox": [
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "Mozilla\\Firefox\\Profiles"),
        ],
    }
    
    @staticmethod
    def format_size(size_bytes: int) -> str:
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.2f} TB"
    
    @staticmethod
    def get_folder_size(path: str) -> int:
        total = 0
        try:
            for dirpath, _, filenames in os.walk(path):
                for f in filenames:
                    try:
                        total += os.path.getsize(os.path.join(dirpath, f))
                    except (OSError, FileNotFoundError):
                        pass
        except (PermissionError, OSError):
            pass
        return total
    
    @staticmethod
    def scan_temp_files() -> Dict[str, Any]:
        files = []
        total_size = 0
        
        for temp_path in CleanerService.TEMP_LOCATIONS:
            if not os.path.exists(temp_path):
                continue
            try:
                for item in os.listdir(temp_path):
                    item_path = os.path.join(temp_path, item)
                    try:
                        if os.path.isfile(item_path):
                            size = os.path.getsize(item_path)
                            mtime = datetime.fromtimestamp(os.path.getmtime(item_path))
                        else:
                            size = CleanerService.get_folder_size(item_path)
                            mtime = datetime.fromtimestamp(os.path.getmtime(item_path))
                        
                        files.append({
                            "path": item_path,
                            "name": item,
                            "size": size,
                            "size_formatted": CleanerService.format_size(size),
                            "modified": mtime.strftime("%Y-%m-%d %H:%M"),
                            "type": "folder" if os.path.isdir(item_path) else "file"
                        })
                        total_size += size
                    except (OSError, PermissionError):
                        continue
            except (PermissionError, OSError):
                continue
        
        log_action("INFO", "cleaner", "scan_temp_files", f"Found {len(files)} items")
        return {
            "files": files,
            "total_count": len(files),
            "total_size": total_size,
            "total_size_formatted": CleanerService.format_size(total_size)
        }
    
    @staticmethod
    def clean_temp_files() -> Dict[str, Any]:
        deleted_count = 0
        deleted_size = 0
        errors = []
        
        for temp_path in CleanerService.TEMP_LOCATIONS:
            if not os.path.exists(temp_path):
                continue
            try:
                for item in os.listdir(temp_path):
                    item_path = os.path.join(temp_path, item)
                    try:
                        if os.path.isfile(item_path):
                            size = os.path.getsize(item_path)
                            os.remove(item_path)
                        else:
                            size = CleanerService.get_folder_size(item_path)
                            shutil.rmtree(item_path, ignore_errors=True)
                        deleted_count += 1
                        deleted_size += size
                    except (OSError, PermissionError) as e:
                        errors.append(f"{item}: {str(e)[:50]}")
            except (PermissionError, OSError):
                continue
        
        save_cleanup_history("temp_files", deleted_count, deleted_size)
        log_action("INFO", "cleaner", "clean_temp_files", f"Deleted {deleted_count} items")
        
        return {
            "success": True,
            "deleted_count": deleted_count,
            "deleted_size": deleted_size,
            "deleted_size_formatted": CleanerService.format_size(deleted_size),
            "errors": errors[:5]
        }
    
    @staticmethod
    def empty_recycle_bin() -> Dict[str, Any]:
        import subprocess
        try:
            subprocess.run(
                ['powershell', '-Command', 'Clear-RecycleBin -Force -ErrorAction SilentlyContinue'],
                capture_output=True, timeout=30
            )
            save_cleanup_history("recycle_bin", 0, 0, "Recycle bin emptied")
            log_action("INFO", "cleaner", "empty_recycle_bin", "Recycle bin emptied")
            return {"success": True, "message": "Recycle bin emptied"}
        except Exception as e:
            log_action("ERROR", "cleaner", "empty_recycle_bin", str(e), "error")
            return {"success": False, "error": str(e)}
    
    @staticmethod
    def scan_browser_cache(browser: str = "all") -> Dict[str, Any]:
        results = {}
        total_size = 0
        browsers = CleanerService.BROWSER_CACHES.keys() if browser == "all" else [browser]
        
        for b in browsers:
            if b not in CleanerService.BROWSER_CACHES:
                continue
            browser_size = 0
            for cache_path in CleanerService.BROWSER_CACHES[b]:
                if os.path.exists(cache_path):
                    browser_size += CleanerService.get_folder_size(cache_path)
            
            results[b] = {
                "size": browser_size,
                "size_formatted": CleanerService.format_size(browser_size)
            }
            total_size += browser_size
        
        return {
            "browsers": results,
            "total_size": total_size,
            "total_size_formatted": CleanerService.format_size(total_size)
        }
    
    @staticmethod
    def clean_browser_cache(browser: str = "all") -> Dict[str, Any]:
        deleted_size = 0
        browsers = CleanerService.BROWSER_CACHES.keys() if browser == "all" else [browser]
        results = {}
        
        for b in browsers:
            if b not in CleanerService.BROWSER_CACHES:
                continue
            browser_size = 0
            for cache_path in CleanerService.BROWSER_CACHES[b]:
                if os.path.exists(cache_path):
                    try:
                        size = CleanerService.get_folder_size(cache_path)
                        if b == "firefox":
                            for profile in os.listdir(cache_path):
                                cache2 = os.path.join(cache_path, profile, "cache2")
                                if os.path.exists(cache2):
                                    shutil.rmtree(cache2, ignore_errors=True)
                        else:
                            for item in os.listdir(cache_path):
                                item_path = os.path.join(cache_path, item)
                                try:
                                    if os.path.isfile(item_path):
                                        os.remove(item_path)
                                    else:
                                        shutil.rmtree(item_path, ignore_errors=True)
                                except:
                                    pass
                        browser_size += size
                    except:
                        pass
            
            results[b] = {"size_cleaned": browser_size, "size_formatted": CleanerService.format_size(browser_size)}
            deleted_size += browser_size
        
        save_cleanup_history("browser_cache", 0, deleted_size)
        log_action("INFO", "cleaner", "clean_browser_cache", f"Cleaned {CleanerService.format_size(deleted_size)}")
        
        return {
            "success": True,
            "browsers": results,
            "total_size": deleted_size,
            "total_size_formatted": CleanerService.format_size(deleted_size)
        }
    
    @staticmethod
    def scan_all() -> Dict[str, Any]:
        temp = CleanerService.scan_temp_files()
        browser = CleanerService.scan_browser_cache()
        total = temp.get("total_size", 0) + browser.get("total_size", 0)
        
        return {
            "temp_files": temp,
            "browser_cache": browser,
            "total_cleanable_size": total,
            "total_cleanable_formatted": CleanerService.format_size(total)
        }
    
    @staticmethod
    def clean_all() -> Dict[str, Any]:
        temp = CleanerService.clean_temp_files()
        recycle = CleanerService.empty_recycle_bin()
        browser = CleanerService.clean_browser_cache()
        
        total = temp.get("deleted_size", 0) + browser.get("total_size", 0)
        
        return {
            "temp_files": temp,
            "recycle_bin": recycle,
            "browser_cache": browser,
            "total_cleaned": total,
            "total_cleaned_formatted": CleanerService.format_size(total)
        }
