"""
System information and monitoring service
"""
import platform
import socket
import psutil
import os
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from backend.database import log_action, save_system_snapshot


class SystemService:
    """Service for system information and monitoring"""
    
    @staticmethod
    def get_system_info() -> Dict[str, Any]:
        """Get general system information"""
        try:
            uname = platform.uname()
            boot_time = datetime.fromtimestamp(psutil.boot_time())
            uptime = datetime.now() - boot_time
            
            # Format uptime
            days = uptime.days
            hours, remainder = divmod(uptime.seconds, 3600)
            minutes, seconds = divmod(remainder, 60)
            uptime_str = f"{days}d {hours}h {minutes}m {seconds}s"
            
            info = {
                "hostname": socket.gethostname(),
                "os": f"{uname.system} {uname.release}",
                "os_version": uname.version,
                "architecture": uname.machine,
                "processor": uname.processor or platform.processor(),
                "python_version": platform.python_version(),
                "boot_time": boot_time.strftime("%Y-%m-%d %H:%M:%S"),
                "uptime": uptime_str,
                "uptime_seconds": int(uptime.total_seconds()),
                "username": os.environ.get("USERNAME", "Unknown"),
                "computer_name": os.environ.get("COMPUTERNAME", "Unknown"),
            }
            
            log_action("INFO", "system", "get_system_info", "System info retrieved")
            return info
            
        except Exception as e:
            log_action("ERROR", "system", "get_system_info", str(e), "error")
            raise
    
    @staticmethod
    def get_cpu_info() -> Dict[str, Any]:
        """Get CPU information and usage"""
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_percent_per_core = psutil.cpu_percent(interval=0.1, percpu=True)
            cpu_freq = psutil.cpu_freq()
            cpu_count = psutil.cpu_count()
            cpu_count_logical = psutil.cpu_count(logical=True)
            
            info = {
                "usage_percent": cpu_percent,
                "usage_per_core": cpu_percent_per_core,
                "cores_physical": cpu_count,
                "cores_logical": cpu_count_logical,
                "frequency_current": round(cpu_freq.current, 2) if cpu_freq else 0,
                "frequency_max": round(cpu_freq.max, 2) if cpu_freq else 0,
                "frequency_min": round(cpu_freq.min, 2) if cpu_freq else 0,
            }
            
            return info
            
        except Exception as e:
            log_action("ERROR", "system", "get_cpu_info", str(e), "error")
            raise
    
    @staticmethod
    def get_memory_info() -> Dict[str, Any]:
        """Get memory information and usage"""
        try:
            mem = psutil.virtual_memory()
            swap = psutil.swap_memory()
            
            info = {
                "total": mem.total,
                "total_gb": round(mem.total / (1024**3), 2),
                "available": mem.available,
                "available_gb": round(mem.available / (1024**3), 2),
                "used": mem.used,
                "used_gb": round(mem.used / (1024**3), 2),
                "percent": mem.percent,
                "swap_total": swap.total,
                "swap_total_gb": round(swap.total / (1024**3), 2),
                "swap_used": swap.used,
                "swap_used_gb": round(swap.used / (1024**3), 2),
                "swap_percent": swap.percent,
            }
            
            return info
            
        except Exception as e:
            log_action("ERROR", "system", "get_memory_info", str(e), "error")
            raise
    
    @staticmethod
    def get_disk_info() -> List[Dict[str, Any]]:
        """Get disk information for all partitions"""
        try:
            disks = []
            partitions = psutil.disk_partitions()
            
            for partition in partitions:
                try:
                    usage = psutil.disk_usage(partition.mountpoint)
                    disk_info = {
                        "device": partition.device,
                        "mountpoint": partition.mountpoint,
                        "fstype": partition.fstype,
                        "total": usage.total,
                        "total_gb": round(usage.total / (1024**3), 2),
                        "used": usage.used,
                        "used_gb": round(usage.used / (1024**3), 2),
                        "free": usage.free,
                        "free_gb": round(usage.free / (1024**3), 2),
                        "percent": usage.percent,
                    }
                    disks.append(disk_info)
                except (PermissionError, OSError):
                    continue
            
            return disks
            
        except Exception as e:
            log_action("ERROR", "system", "get_disk_info", str(e), "error")
            raise
    
    @staticmethod
    def get_network_info() -> Dict[str, Any]:
        """Get network information"""
        try:
            net_io = psutil.net_io_counters()
            net_if = psutil.net_if_addrs()
            net_stats = psutil.net_if_stats()
            
            interfaces = []
            for iface_name, addrs in net_if.items():
                stats = net_stats.get(iface_name)
                iface_info = {
                    "name": iface_name,
                    "is_up": stats.isup if stats else False,
                    "speed": stats.speed if stats else 0,
                    "addresses": []
                }
                
                for addr in addrs:
                    if addr.family.name == "AF_INET":
                        iface_info["addresses"].append({
                            "type": "IPv4",
                            "address": addr.address,
                            "netmask": addr.netmask
                        })
                    elif addr.family.name == "AF_INET6":
                        iface_info["addresses"].append({
                            "type": "IPv6",
                            "address": addr.address
                        })
                
                interfaces.append(iface_info)
            
            info = {
                "bytes_sent": net_io.bytes_sent,
                "bytes_sent_gb": round(net_io.bytes_sent / (1024**3), 2),
                "bytes_recv": net_io.bytes_recv,
                "bytes_recv_gb": round(net_io.bytes_recv / (1024**3), 2),
                "packets_sent": net_io.packets_sent,
                "packets_recv": net_io.packets_recv,
                "errors_in": net_io.errin,
                "errors_out": net_io.errout,
                "interfaces": interfaces,
            }
            
            return info
            
        except Exception as e:
            log_action("ERROR", "system", "get_network_info", str(e), "error")
            raise
    
    @staticmethod
    def get_processes_info(sort_by: str = "memory", limit: int = 20) -> List[Dict[str, Any]]:
        """Get top processes by resource usage"""
        try:
            processes = []
            
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent', 
                                              'memory_info', 'status', 'create_time', 'username']):
                try:
                    pinfo = proc.info
                    processes.append({
                        "pid": pinfo['pid'],
                        "name": pinfo['name'],
                        "cpu_percent": round(pinfo['cpu_percent'] or 0, 1),
                        "memory_percent": round(pinfo['memory_percent'] or 0, 1),
                        "memory_mb": round((pinfo['memory_info'].rss if pinfo['memory_info'] else 0) / (1024**2), 1),
                        "status": pinfo['status'],
                        "username": pinfo['username'] or "N/A",
                    })
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    continue
            
            # Sort processes
            if sort_by == "cpu":
                processes.sort(key=lambda x: x['cpu_percent'], reverse=True)
            elif sort_by == "memory":
                processes.sort(key=lambda x: x['memory_percent'], reverse=True)
            elif sort_by == "name":
                processes.sort(key=lambda x: x['name'].lower())
            
            return processes[:limit]
            
        except Exception as e:
            log_action("ERROR", "system", "get_processes_info", str(e), "error")
            raise
    
    @staticmethod
    def get_temperatures() -> Optional[Dict[str, Any]]:
        """Get system temperatures (if available)"""
        try:
            temps = {}
            if hasattr(psutil, "sensors_temperatures"):
                sensor_temps = psutil.sensors_temperatures()
                if sensor_temps:
                    for name, entries in sensor_temps.items():
                        temps[name] = []
                        for entry in entries:
                            temps[name].append({
                                "label": entry.label or "N/A",
                                "current": entry.current,
                                "high": entry.high,
                                "critical": entry.critical,
                            })
            return temps if temps else None
        except Exception:
            return None
    
    @staticmethod
    def get_battery_info() -> Optional[Dict[str, Any]]:
        """Get battery information (if available)"""
        try:
            battery = psutil.sensors_battery()
            if battery:
                return {
                    "percent": battery.percent,
                    "power_plugged": battery.power_plugged,
                    "secsleft": battery.secsleft if battery.secsleft != psutil.POWER_TIME_UNLIMITED else -1,
                    "time_left": str(timedelta(seconds=battery.secsleft)) if battery.secsleft > 0 else "N/A",
                }
            return None
        except Exception:
            return None
    
    @staticmethod
    def get_full_dashboard() -> Dict[str, Any]:
        """Get all system information for dashboard"""
        try:
            cpu = SystemService.get_cpu_info()
            memory = SystemService.get_memory_info()
            disks = SystemService.get_disk_info()
            network = SystemService.get_network_info()
            
            # Save snapshot
            main_disk = disks[0] if disks else {"percent": 0}
            save_system_snapshot(
                cpu=cpu["usage_percent"],
                memory=memory["percent"],
                disk=main_disk["percent"],
                net_sent=network["bytes_sent"],
                net_recv=network["bytes_recv"],
                processes=len(list(psutil.process_iter()))
            )
            
            return {
                "system": SystemService.get_system_info(),
                "cpu": cpu,
                "memory": memory,
                "disks": disks,
                "network": network,
                "temperatures": SystemService.get_temperatures(),
                "battery": SystemService.get_battery_info(),
                "timestamp": datetime.now().isoformat(),
            }
            
        except Exception as e:
            log_action("ERROR", "system", "get_full_dashboard", str(e), "error")
            raise
    
    @staticmethod
    def kill_process(pid: int) -> Dict[str, Any]:
        """Kill a process by PID"""
        try:
            proc = psutil.Process(pid)
            proc_name = proc.name()
            proc.terminate()
            
            log_action("WARNING", "system", "kill_process", 
                      f"Terminated process {proc_name} (PID: {pid})")
            
            return {
                "success": True,
                "message": f"Process {proc_name} (PID: {pid}) terminated",
                "pid": pid,
                "name": proc_name
            }
            
        except psutil.NoSuchProcess:
            return {"success": False, "message": f"Process {pid} not found"}
        except psutil.AccessDenied:
            return {"success": False, "message": f"Access denied to terminate process {pid}"}
        except Exception as e:
            log_action("ERROR", "system", "kill_process", str(e), "error")
            return {"success": False, "message": str(e)}
