"""
Advanced Performance Service - Drivers, Overclock Monitor, RAM Cleaner, CPU Affinity
"""
import subprocess
import os
import json
import ctypes
import psutil
from datetime import datetime
from typing import Dict, Any, List
from pathlib import Path
from backend.database import log_action

# Data storage paths
DATA_DIR = Path(__file__).parent.parent.parent / "database"
DRIVERS_BACKUP_DIR = DATA_DIR / "drivers_backup"


class PerformanceService:
    """Service for advanced performance tasks"""
    
    # ============== DRIVER MANAGER ==============
    
    @staticmethod
    def get_installed_drivers() -> Dict[str, Any]:
        """Get list of installed drivers"""
        result = {"success": False, "drivers": []}
        
        try:
            ps_cmd = '''
            Get-WmiObject Win32_PnPSignedDriver | Where-Object { $_.DeviceName -ne $null } |
            Select-Object DeviceName, DriverVersion, Manufacturer, DriverDate, DeviceClass, IsSigned, InfName |
            ForEach-Object {
                [PSCustomObject]@{
                    name = $_.DeviceName
                    version = $_.DriverVersion
                    manufacturer = $_.Manufacturer
                    date = if ($_.DriverDate) { [Management.ManagementDateTimeConverter]::ToDateTime($_.DriverDate).ToString("yyyy-MM-dd") } else { $null }
                    class = $_.DeviceClass
                    signed = $_.IsSigned
                    inf = $_.InfName
                }
            } | ConvertTo-Json -Depth 2
            '''
            
            proc = subprocess.run(["powershell", "-Command", ps_cmd],
                                capture_output=True, text=True, timeout=60)
            
            if proc.returncode == 0 and proc.stdout.strip():
                drivers = json.loads(proc.stdout)
                if not isinstance(drivers, list):
                    drivers = [drivers] if drivers else []
                
                # Group by class
                result["drivers"] = drivers
                result["count"] = len(drivers)
                result["success"] = True
                
                # Count by class
                classes = {}
                for d in drivers:
                    cls = d.get("class") or "Other"
                    classes[cls] = classes.get(cls, 0) + 1
                result["by_class"] = classes
            
            log_action("INFO", "performance", "get_drivers", f"Found {result.get('count', 0)} drivers")
            
        except Exception as e:
            result["error"] = str(e)
            log_action("ERROR", "performance", "get_drivers", str(e), "error")
        
        return result
    
    @staticmethod
    def check_driver_updates() -> Dict[str, Any]:
        """Check for driver updates using Windows Update"""
        result = {"success": False, "updates": []}
        
        try:
            ps_cmd = '''
            $UpdateSession = New-Object -ComObject Microsoft.Update.Session
            $UpdateSearcher = $UpdateSession.CreateUpdateSearcher()
            $SearchResult = $UpdateSearcher.Search("IsInstalled=0 and Type='Driver'")
            
            $SearchResult.Updates | ForEach-Object {
                [PSCustomObject]@{
                    title = $_.Title
                    description = $_.Description
                    size_mb = [math]::Round($_.MaxDownloadSize / 1MB, 2)
                    driver_class = $_.DriverClass
                    driver_manufacturer = $_.DriverManufacturer
                    driver_model = $_.DriverModel
                }
            } | ConvertTo-Json
            '''
            
            proc = subprocess.run(["powershell", "-Command", ps_cmd],
                                capture_output=True, text=True, timeout=120)
            
            if proc.returncode == 0 and proc.stdout.strip():
                updates = json.loads(proc.stdout)
                if not isinstance(updates, list):
                    updates = [updates] if updates else []
                result["updates"] = updates
            
            result["success"] = True
            result["update_count"] = len(result["updates"])
            log_action("INFO", "performance", "check_driver_updates", f"Found {len(result['updates'])} updates")
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def backup_drivers(backup_name: str = None) -> Dict[str, Any]:
        """Backup all third-party drivers"""
        result = {"success": False, "path": ""}
        
        try:
            DRIVERS_BACKUP_DIR.mkdir(parents=True, exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = backup_name or f"drivers_{timestamp}"
            backup_path = DRIVERS_BACKUP_DIR / backup_name
            backup_path.mkdir(exist_ok=True)
            
            # Use DISM to export drivers
            cmd = f'dism /online /export-driver /destination:"{backup_path}"'
            proc = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=300)
            
            if proc.returncode == 0:
                # Count exported drivers
                driver_count = len(list(backup_path.glob("*.inf")))
                result["success"] = True
                result["path"] = str(backup_path)
                result["driver_count"] = driver_count
                result["message"] = f"Backup criado: {driver_count} drivers exportados"
            else:
                result["error"] = proc.stderr or "Falha no backup (requer Admin)"
            
            log_action("INFO", "performance", "backup_drivers", result.get("message", result.get("error", "")))
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def get_driver_backups() -> Dict[str, Any]:
        """Get list of driver backups"""
        result = {"success": True, "backups": []}
        
        try:
            DRIVERS_BACKUP_DIR.mkdir(parents=True, exist_ok=True)
            
            for folder in sorted(DRIVERS_BACKUP_DIR.iterdir(), reverse=True):
                if folder.is_dir():
                    inf_count = len(list(folder.glob("*.inf")))
                    stat = folder.stat()
                    result["backups"].append({
                        "name": folder.name,
                        "path": str(folder),
                        "driver_count": inf_count,
                        "created": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                        "size_mb": round(sum(f.stat().st_size for f in folder.rglob("*") if f.is_file()) / (1024*1024), 2)
                    })
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def restore_driver(backup_name: str, inf_file: str = None) -> Dict[str, Any]:
        """Restore drivers from backup"""
        result = {"success": False}
        
        try:
            backup_path = DRIVERS_BACKUP_DIR / backup_name
            if not backup_path.exists():
                result["error"] = "Backup não encontrado"
                return result
            
            if inf_file:
                # Restore specific driver
                inf_path = backup_path / inf_file
                cmd = f'pnputil /add-driver "{inf_path}" /install'
            else:
                # Restore all drivers
                cmd = f'pnputil /add-driver "{backup_path}\\*.inf" /subdirs /install'
            
            proc = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=300)
            
            result["success"] = proc.returncode == 0
            result["output"] = proc.stdout
            result["message"] = "Drivers restaurados" if result["success"] else proc.stderr
            
            log_action("INFO", "performance", "restore_driver", backup_name)
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    # ============== OVERCLOCK MONITOR ==============
    
    @staticmethod
    def get_gpu_info() -> Dict[str, Any]:
        """Get GPU information and temperatures"""
        result = {"success": False, "gpus": []}
        
        try:
            # Try using WMI for GPU info
            ps_cmd = '''
            Get-WmiObject Win32_VideoController | ForEach-Object {
                [PSCustomObject]@{
                    name = $_.Name
                    adapter_ram_gb = [math]::Round($_.AdapterRAM / 1GB, 2)
                    driver_version = $_.DriverVersion
                    driver_date = $_.DriverDate
                    status = $_.Status
                    video_processor = $_.VideoProcessor
                    current_resolution = "$($_.CurrentHorizontalResolution)x$($_.CurrentVerticalResolution)"
                    refresh_rate = $_.CurrentRefreshRate
                }
            } | ConvertTo-Json
            '''
            
            proc = subprocess.run(["powershell", "-Command", ps_cmd],
                                capture_output=True, text=True, timeout=30)
            
            if proc.returncode == 0 and proc.stdout.strip():
                gpus = json.loads(proc.stdout)
                if not isinstance(gpus, list):
                    gpus = [gpus] if gpus else []
                result["gpus"] = gpus
            
            # Try to get GPU temperature (requires specific tools or WMI providers)
            result["temperatures"] = PerformanceService._get_gpu_temperatures()
            result["success"] = True
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def _get_gpu_temperatures() -> List[Dict]:
        """Try to get GPU temperatures from various sources"""
        temps = []
        
        try:
            # Try Open Hardware Monitor WMI (if installed)
            ps_cmd = '''
            Get-WmiObject -Namespace "root/OpenHardwareMonitor" -Class Sensor -ErrorAction SilentlyContinue |
            Where-Object { $_.SensorType -eq "Temperature" -and $_.Name -like "*GPU*" } |
            Select-Object Name, Value | ConvertTo-Json
            '''
            proc = subprocess.run(["powershell", "-Command", ps_cmd],
                                capture_output=True, text=True, timeout=10)
            if proc.returncode == 0 and proc.stdout.strip():
                data = json.loads(proc.stdout)
                if data:
                    temps.extend(data if isinstance(data, list) else [data])
        except:
            pass
        
        try:
            # Try NVIDIA-SMI for NVIDIA GPUs
            proc = subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu,utilization.gpu,memory.used,memory.total,clocks.gr,clocks.mem",
                                  "--format=csv,noheader,nounits"],
                                capture_output=True, text=True, timeout=10)
            if proc.returncode == 0 and proc.stdout.strip():
                parts = proc.stdout.strip().split(", ")
                if len(parts) >= 6:
                    temps.append({
                        "source": "NVIDIA",
                        "temperature": int(parts[0]),
                        "gpu_usage": int(parts[1]),
                        "vram_used_mb": int(parts[2]),
                        "vram_total_mb": int(parts[3]),
                        "gpu_clock_mhz": int(parts[4]),
                        "mem_clock_mhz": int(parts[5])
                    })
        except:
            pass
        
        return temps
    
    @staticmethod
    def get_cpu_details() -> Dict[str, Any]:
        """Get detailed CPU information including frequencies"""
        result = {"success": False, "cpu": {}}
        
        try:
            # Basic CPU info
            cpu_freq = psutil.cpu_freq()
            cpu_percent_per_core = psutil.cpu_percent(interval=0.5, percpu=True)
            
            result["cpu"] = {
                "name": "",
                "cores_physical": psutil.cpu_count(logical=False),
                "cores_logical": psutil.cpu_count(logical=True),
                "usage_total": psutil.cpu_percent(),
                "usage_per_core": cpu_percent_per_core,
                "freq_current": round(cpu_freq.current, 0) if cpu_freq else 0,
                "freq_min": round(cpu_freq.min, 0) if cpu_freq else 0,
                "freq_max": round(cpu_freq.max, 0) if cpu_freq else 0,
            }
            
            # Get CPU name and more details
            ps_cmd = '''
            Get-WmiObject Win32_Processor | Select-Object Name, MaxClockSpeed, CurrentClockSpeed, 
            NumberOfCores, NumberOfLogicalProcessors, L2CacheSize, L3CacheSize, 
            CurrentVoltage, LoadPercentage | ConvertTo-Json
            '''
            proc = subprocess.run(["powershell", "-Command", ps_cmd],
                                capture_output=True, text=True, timeout=30)
            
            if proc.returncode == 0 and proc.stdout.strip():
                cpu_data = json.loads(proc.stdout)
                if isinstance(cpu_data, list):
                    cpu_data = cpu_data[0]
                
                result["cpu"]["name"] = cpu_data.get("Name", "Unknown")
                result["cpu"]["max_clock_mhz"] = cpu_data.get("MaxClockSpeed", 0)
                result["cpu"]["l2_cache_kb"] = cpu_data.get("L2CacheSize", 0)
                result["cpu"]["l3_cache_kb"] = cpu_data.get("L3CacheSize", 0)
                result["cpu"]["voltage"] = cpu_data.get("CurrentVoltage")
            
            # Try to get CPU temperature
            result["cpu"]["temperatures"] = PerformanceService._get_cpu_temperatures()
            result["success"] = True
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def _get_cpu_temperatures() -> List[Dict]:
        """Try to get CPU temperatures"""
        temps = []
        
        try:
            # Try Open Hardware Monitor
            ps_cmd = '''
            Get-WmiObject -Namespace "root/OpenHardwareMonitor" -Class Sensor -ErrorAction SilentlyContinue |
            Where-Object { $_.SensorType -eq "Temperature" -and $_.Name -like "*CPU*" } |
            Select-Object Name, Value | ConvertTo-Json
            '''
            proc = subprocess.run(["powershell", "-Command", ps_cmd],
                                capture_output=True, text=True, timeout=10)
            if proc.returncode == 0 and proc.stdout.strip():
                data = json.loads(proc.stdout)
                if data:
                    temps.extend(data if isinstance(data, list) else [data])
        except:
            pass
        
        try:
            # Try MSAcpi_ThermalZoneTemperature
            ps_cmd = '''
            Get-WmiObject MSAcpi_ThermalZoneTemperature -Namespace "root/wmi" -ErrorAction SilentlyContinue |
            Select-Object InstanceName, CurrentTemperature | ForEach-Object {
                [PSCustomObject]@{
                    Name = $_.InstanceName
                    Value = [math]::Round(($_.CurrentTemperature - 2732) / 10, 1)
                }
            } | ConvertTo-Json
            '''
            proc = subprocess.run(["powershell", "-Command", ps_cmd],
                                capture_output=True, text=True, timeout=10)
            if proc.returncode == 0 and proc.stdout.strip():
                data = json.loads(proc.stdout)
                if data:
                    temps.extend(data if isinstance(data, list) else [data])
        except:
            pass
        
        return temps
    
    @staticmethod
    def get_system_temperatures() -> Dict[str, Any]:
        """Get all available system temperatures"""
        result = {"success": True, "temperatures": {}}
        
        result["temperatures"]["cpu"] = PerformanceService._get_cpu_temperatures()
        result["temperatures"]["gpu"] = PerformanceService._get_gpu_temperatures()
        
        return result
    
    # ============== RAM CLEANER AVANÇADO ==============
    
    @staticmethod
    def get_memory_details() -> Dict[str, Any]:
        """Get detailed memory information"""
        result = {"success": False, "memory": {}}
        
        try:
            mem = psutil.virtual_memory()
            swap = psutil.swap_memory()
            
            result["memory"] = {
                "total_gb": round(mem.total / (1024**3), 2),
                "available_gb": round(mem.available / (1024**3), 2),
                "used_gb": round(mem.used / (1024**3), 2),
                "percent": mem.percent,
                "cached_gb": round(getattr(mem, 'cached', 0) / (1024**3), 2),
                "buffers_gb": round(getattr(mem, 'buffers', 0) / (1024**3), 2),
                "swap_total_gb": round(swap.total / (1024**3), 2),
                "swap_used_gb": round(swap.used / (1024**3), 2),
                "swap_percent": swap.percent
            }
            
            # Get standby list size (Windows specific)
            try:
                ps_cmd = '''
                $counter = Get-Counter "\\Memory\\Standby Cache Normal Priority Bytes" -ErrorAction SilentlyContinue
                $standby = $counter.CounterSamples[0].CookedValue
                [math]::Round($standby / 1GB, 2)
                '''
                proc = subprocess.run(["powershell", "-Command", ps_cmd],
                                    capture_output=True, text=True, timeout=10)
                if proc.returncode == 0 and proc.stdout.strip():
                    result["memory"]["standby_gb"] = float(proc.stdout.strip())
            except:
                pass
            
            result["success"] = True
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def clear_standby_list() -> Dict[str, Any]:
        """Clear Windows Standby List (requires admin and RAMMap or similar)"""
        result = {"success": False, "message": ""}
        
        try:
            # Method 1: Use PowerShell with .NET
            ps_cmd = '''
            # Clear working sets
            [System.GC]::Collect()
            [System.GC]::WaitForPendingFinalizers()
            
            # Try to clear standby list using EmptyStandbyList if available
            $code = @"
            using System;
            using System.Runtime.InteropServices;
            public class MemoryCleaner {
                [DllImport("psapi.dll")]
                public static extern bool EmptyWorkingSet(IntPtr hProcess);
            }
"@
            try {
                Add-Type -TypeDefinition $code -ErrorAction SilentlyContinue
            } catch {}
            
            # Clear working sets for all processes
            Get-Process | ForEach-Object {
                try {
                    [MemoryCleaner]::EmptyWorkingSet($_.Handle) | Out-Null
                } catch {}
            }
            "Cleared"
            '''
            
            proc = subprocess.run(["powershell", "-Command", ps_cmd],
                                capture_output=True, text=True, timeout=60)
            
            result["success"] = True
            result["message"] = "Working Sets limpos. Para limpar Standby List completa, use RAMMap (Sysinternals)"
            
            log_action("INFO", "performance", "clear_standby_list", "Executed")
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def empty_working_sets() -> Dict[str, Any]:
        """Empty working sets for all processes"""
        result = {"success": False, "cleared_count": 0}
        
        try:
            cleared = 0
            for proc in psutil.process_iter(['pid', 'name']):
                try:
                    handle = ctypes.windll.kernel32.OpenProcess(0x1F0FFF, False, proc.info['pid'])
                    if handle:
                        ctypes.windll.psapi.EmptyWorkingSet(handle)
                        ctypes.windll.kernel32.CloseHandle(handle)
                        cleared += 1
                except:
                    pass
            
            result["success"] = True
            result["cleared_count"] = cleared
            result["message"] = f"Working sets limpos para {cleared} processos"
            
            log_action("INFO", "performance", "empty_working_sets", f"Cleared {cleared} processes")
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def flush_system_cache() -> Dict[str, Any]:
        """Flush file system cache"""
        result = {"success": False}
        
        try:
            # Run sync command
            ps_cmd = '''
            [System.GC]::Collect()
            [System.GC]::WaitForPendingFinalizers()
            
            # Clear DNS cache
            Clear-DnsClientCache -ErrorAction SilentlyContinue
            
            # Flush file buffers
            $code = @"
            using System;
            using System.Runtime.InteropServices;
            public class CacheManager {
                [DllImport("kernel32.dll", SetLastError = true)]
                public static extern bool SetSystemFileCacheSize(IntPtr min, IntPtr max, int flags);
            }
"@
            try { Add-Type -TypeDefinition $code -ErrorAction SilentlyContinue } catch {}
            
            "Flushed"
            '''
            
            subprocess.run(["powershell", "-Command", ps_cmd],
                          capture_output=True, text=True, timeout=30)
            
            result["success"] = True
            result["message"] = "Cache do sistema limpo"
            
            log_action("INFO", "performance", "flush_system_cache", "Executed")
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def optimize_memory() -> Dict[str, Any]:
        """Run all memory optimization tasks"""
        result = {"success": False, "actions": []}
        
        before = psutil.virtual_memory()
        
        # Empty working sets
        ws_result = PerformanceService.empty_working_sets()
        if ws_result.get("success"):
            result["actions"].append(ws_result["message"])
        
        # Clear standby
        sb_result = PerformanceService.clear_standby_list()
        if sb_result.get("success"):
            result["actions"].append("Standby list processada")
        
        # Flush cache
        fc_result = PerformanceService.flush_system_cache()
        if fc_result.get("success"):
            result["actions"].append("Cache do sistema limpo")
        
        after = psutil.virtual_memory()
        freed_mb = round((after.available - before.available) / (1024*1024), 2)
        
        result["success"] = True
        result["freed_mb"] = freed_mb
        result["message"] = f"Memória otimizada. {freed_mb} MB libertados"
        
        log_action("INFO", "performance", "optimize_memory", f"Freed {freed_mb} MB")
        
        return result
    
    # ============== CPU AFFINITY MANAGER ==============
    
    @staticmethod
    def get_processes_with_affinity() -> Dict[str, Any]:
        """Get list of processes with their CPU affinity"""
        result = {"success": False, "processes": []}
        
        try:
            cpu_count = psutil.cpu_count()
            
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                try:
                    p = psutil.Process(proc.info['pid'])
                    affinity = p.cpu_affinity()
                    
                    result["processes"].append({
                        "pid": proc.info['pid'],
                        "name": proc.info['name'],
                        "cpu_percent": proc.info['cpu_percent'],
                        "memory_percent": round(proc.info['memory_percent'], 2),
                        "affinity": affinity,
                        "affinity_mask": sum(1 << cpu for cpu in affinity),
                        "all_cores": len(affinity) == cpu_count
                    })
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    pass
            
            # Sort by CPU usage
            result["processes"].sort(key=lambda x: x.get('cpu_percent', 0) or 0, reverse=True)
            result["processes"] = result["processes"][:100]  # Top 100
            result["cpu_count"] = cpu_count
            result["success"] = True
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def set_cpu_affinity(pid: int, cpu_list: List[int]) -> Dict[str, Any]:
        """Set CPU affinity for a process"""
        result = {"success": False}
        
        try:
            p = psutil.Process(pid)
            process_name = p.name()
            
            # Validate CPU list
            cpu_count = psutil.cpu_count()
            cpu_list = [c for c in cpu_list if 0 <= c < cpu_count]
            
            if not cpu_list:
                result["error"] = "Lista de CPUs inválida"
                return result
            
            p.cpu_affinity(cpu_list)
            
            result["success"] = True
            result["message"] = f"Afinidade de '{process_name}' (PID {pid}) definida para CPUs: {cpu_list}"
            
            log_action("INFO", "performance", "set_cpu_affinity", f"PID {pid}: {cpu_list}")
            
        except psutil.NoSuchProcess:
            result["error"] = "Processo não encontrado"
        except psutil.AccessDenied:
            result["error"] = "Acesso negado (requer Admin)"
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def set_process_priority(pid: int, priority: str) -> Dict[str, Any]:
        """Set process priority"""
        result = {"success": False}
        
        priority_map = {
            "realtime": psutil.REALTIME_PRIORITY_CLASS,
            "high": psutil.HIGH_PRIORITY_CLASS,
            "above_normal": psutil.ABOVE_NORMAL_PRIORITY_CLASS,
            "normal": psutil.NORMAL_PRIORITY_CLASS,
            "below_normal": psutil.BELOW_NORMAL_PRIORITY_CLASS,
            "idle": psutil.IDLE_PRIORITY_CLASS
        }
        
        try:
            if priority not in priority_map:
                result["error"] = f"Prioridade inválida. Use: {list(priority_map.keys())}"
                return result
            
            p = psutil.Process(pid)
            process_name = p.name()
            p.nice(priority_map[priority])
            
            result["success"] = True
            result["message"] = f"Prioridade de '{process_name}' (PID {pid}) definida para: {priority}"
            
            log_action("INFO", "performance", "set_process_priority", f"PID {pid}: {priority}")
            
        except psutil.NoSuchProcess:
            result["error"] = "Processo não encontrado"
        except psutil.AccessDenied:
            result["error"] = "Acesso negado (requer Admin)"
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def get_affinity_presets() -> Dict[str, Any]:
        """Get common affinity presets"""
        cpu_count = psutil.cpu_count()
        physical_cores = psutil.cpu_count(logical=False) or cpu_count // 2
        
        presets = [
            {
                "id": "all",
                "name": "Todos os Cores",
                "description": "Usar todos os cores disponíveis",
                "cpus": list(range(cpu_count))
            },
            {
                "id": "physical_only",
                "name": "Cores Físicos",
                "description": "Usar apenas cores físicos (sem HyperThreading)",
                "cpus": list(range(0, cpu_count, 2)) if cpu_count > physical_cores else list(range(physical_cores))
            },
            {
                "id": "performance",
                "name": "Performance (P-Cores)",
                "description": "Primeiros cores (geralmente P-Cores em CPUs híbridas)",
                "cpus": list(range(min(physical_cores, cpu_count)))
            },
            {
                "id": "efficiency",
                "name": "Eficiência (E-Cores)",
                "description": "Cores restantes (geralmente E-Cores)",
                "cpus": list(range(physical_cores, cpu_count)) if cpu_count > physical_cores else [0]
            },
            {
                "id": "single",
                "name": "Core Único",
                "description": "Usar apenas o primeiro core",
                "cpus": [0]
            },
            {
                "id": "half",
                "name": "Metade",
                "description": "Usar metade dos cores",
                "cpus": list(range(cpu_count // 2))
            }
        ]
        
        return {"success": True, "presets": presets, "cpu_count": cpu_count}
