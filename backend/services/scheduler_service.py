"""
Task Scheduler Service for automated maintenance
"""
import subprocess
from datetime import datetime, timedelta
from typing import Dict, Any, List
from backend.database import (log_action, save_scheduled_task, get_scheduled_tasks,
                              update_scheduled_task, delete_scheduled_task)


class SchedulerService:
    """Service for scheduling automated maintenance tasks"""
    
    TASK_PREFIX = "QCS_"
    
    @staticmethod
    def create_cleanup_task(name: str, schedule: str, cleanup_types: List[str]) -> Dict[str, Any]:
        """
        Create a scheduled cleanup task
        schedule: daily, weekly, monthly
        cleanup_types: temp, browser, recycle
        """
        try:
            task_name = f"{SchedulerService.TASK_PREFIX}{name}"
            
            # Build the cleanup command
            cleanup_args = ",".join(cleanup_types)
            python_path = "python"
            script_cmd = f'"{python_path}" -c "from backend.services import CleanerService; CleanerService.clean_all()"'
            
            # Schedule mapping
            schedule_map = {
                "daily": "/SC DAILY /ST 03:00",
                "weekly": "/SC WEEKLY /D MON /ST 03:00",
                "monthly": "/SC MONTHLY /D 1 /ST 03:00",
            }
            
            if schedule not in schedule_map:
                return {"success": False, "message": f"Invalid schedule: {schedule}"}
            
            # Create Windows scheduled task
            cmd = f'schtasks /Create /TN "{task_name}" /TR "{script_cmd}" {schedule_map[schedule]} /F'
            
            log_action("INFO", "scheduler", "create_task", f"Creating task: {task_name}")
            
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                # Save to database
                task_id = save_scheduled_task(
                    name=task_name,
                    task_type="cleanup",
                    schedule=schedule,
                    config={"cleanup_types": cleanup_types}
                )
                
                log_action("INFO", "scheduler", "create_task", f"Task created: {task_name}")
                
                return {
                    "success": True,
                    "task_id": task_id,
                    "task_name": task_name,
                    "message": f"Scheduled task '{task_name}' created ({schedule})"
                }
            else:
                log_action("ERROR", "scheduler", "create_task", result.stderr, "error")
                return {"success": False, "message": result.stderr}
                
        except Exception as e:
            log_action("ERROR", "scheduler", "create_task", str(e), "error")
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def delete_task(task_name: str) -> Dict[str, Any]:
        """Delete a scheduled task"""
        try:
            full_name = task_name if task_name.startswith(SchedulerService.TASK_PREFIX) else f"{SchedulerService.TASK_PREFIX}{task_name}"
            
            log_action("INFO", "scheduler", "delete_task", f"Deleting task: {full_name}")
            
            result = subprocess.run(
                f'schtasks /Delete /TN "{full_name}" /F',
                shell=True, capture_output=True, text=True, timeout=15
            )
            
            if result.returncode == 0:
                # Remove from database (find by name)
                tasks = get_scheduled_tasks()
                for task in tasks:
                    if task.get("name") == full_name:
                        delete_scheduled_task(task["id"])
                        break
                
                return {"success": True, "message": f"Task '{full_name}' deleted"}
            else:
                return {"success": False, "message": result.stderr}
                
        except Exception as e:
            log_action("ERROR", "scheduler", "delete_task", str(e), "error")
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def list_tasks() -> Dict[str, Any]:
        """List all QCS scheduled tasks"""
        try:
            # Get from Windows Task Scheduler
            result = subprocess.run(
                f'schtasks /Query /FO CSV /V /TN "\\{SchedulerService.TASK_PREFIX}*"',
                shell=True, capture_output=True, text=True, timeout=30
            )
            
            windows_tasks = []
            if result.returncode == 0 and result.stdout:
                import csv
                from io import StringIO
                reader = csv.DictReader(StringIO(result.stdout))
                for row in reader:
                    task_name = row.get("TaskName", "")
                    if SchedulerService.TASK_PREFIX in task_name:
                        windows_tasks.append({
                            "name": task_name,
                            "status": row.get("Status", ""),
                            "next_run": row.get("Next Run Time", ""),
                            "last_run": row.get("Last Run Time", ""),
                        })
            
            # Get from database
            db_tasks = get_scheduled_tasks()
            
            return {
                "windows_tasks": windows_tasks,
                "database_tasks": db_tasks,
                "count": len(windows_tasks)
            }
            
        except Exception as e:
            return {"windows_tasks": [], "database_tasks": [], "error": str(e)}
    
    @staticmethod
    def enable_task(task_name: str, enabled: bool = True) -> Dict[str, Any]:
        """Enable or disable a scheduled task"""
        try:
            full_name = task_name if task_name.startswith(SchedulerService.TASK_PREFIX) else f"{SchedulerService.TASK_PREFIX}{task_name}"
            action = "/Enable" if enabled else "/Disable"
            
            result = subprocess.run(
                f'schtasks /Change /TN "{full_name}" {action}',
                shell=True, capture_output=True, text=True, timeout=15
            )
            
            if result.returncode == 0:
                # Update database
                tasks = get_scheduled_tasks()
                for task in tasks:
                    if task.get("name") == full_name:
                        update_scheduled_task(task["id"], enabled=enabled)
                        break
                
                status = "enabled" if enabled else "disabled"
                return {"success": True, "message": f"Task '{full_name}' {status}"}
            else:
                return {"success": False, "message": result.stderr}
                
        except Exception as e:
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def run_task_now(task_name: str) -> Dict[str, Any]:
        """Run a scheduled task immediately"""
        try:
            full_name = task_name if task_name.startswith(SchedulerService.TASK_PREFIX) else f"{SchedulerService.TASK_PREFIX}{task_name}"
            
            log_action("INFO", "scheduler", "run_task", f"Running task: {full_name}")
            
            result = subprocess.run(
                f'schtasks /Run /TN "{full_name}"',
                shell=True, capture_output=True, text=True, timeout=15
            )
            
            if result.returncode == 0:
                # Update last run time
                tasks = get_scheduled_tasks()
                for task in tasks:
                    if task.get("name") == full_name:
                        update_scheduled_task(task["id"], last_run=datetime.now())
                        break
                
                return {"success": True, "message": f"Task '{full_name}' started"}
            else:
                return {"success": False, "message": result.stderr}
                
        except Exception as e:
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def get_task_history(task_name: str) -> Dict[str, Any]:
        """Get execution history for a task"""
        try:
            full_name = task_name if task_name.startswith(SchedulerService.TASK_PREFIX) else f"{SchedulerService.TASK_PREFIX}{task_name}"
            
            cmd = f'''
            Get-WinEvent -FilterHashtable @{{
                LogName='Microsoft-Windows-TaskScheduler/Operational';
                ID=102,201
            }} -MaxEvents 50 -ErrorAction SilentlyContinue | 
            Where-Object {{ $_.Message -like "*{full_name}*" }} |
            Select-Object TimeCreated, Id, Message |
            ConvertTo-Json
            '''
            
            result = subprocess.run(
                ['powershell', '-Command', cmd],
                capture_output=True, text=True, timeout=30
            )
            
            if result.returncode == 0 and result.stdout:
                import json
                history = json.loads(result.stdout)
                if isinstance(history, dict):
                    history = [history]
                return {"success": True, "history": history}
            
            return {"success": True, "history": []}
            
        except Exception as e:
            return {"success": False, "history": [], "error": str(e)}
