"""
Hardware information and monitoring service
"""
import subprocess
import platform
import psutil
import os
import json
import time
from typing import Dict, Any, List
from backend.database import log_action

class HardwareService:
    """Service for detailed hardware information and monitoring"""
    
    @staticmethod
    def get_temperatures() -> Dict[str, Any]:
        """Get system temperatures (CPU, GPU, Disks)"""
        temps = {"cpu": [], "gpu": [], "disks": [], "available": False}
        
        try:
            # Try psutil sensors (Linux mainly, limited Windows support)
            if hasattr(psutil, 'sensors_temperatures'):
                sensors = psutil.sensors_temperatures()
                if sensors:
                    temps["available"] = True
                    for name, entries in sensors.items():
                        for entry in entries:
                            temp_info = {
                                "label": entry.label or name,
                                "current": entry.current,
                                "high": entry.high,
                                "critical": entry.critical
                            }
                            if 'core' in name.lower() or 'cpu' in name.lower():
                                temps["cpu"].append(temp_info)
                            elif 'gpu' in name.lower():
                                temps["gpu"].append(temp_info)
            
            # Try WMI for Windows temperatures
            try:
                import wmi
                w = wmi.WMI(namespace="root\\wmi")
                
                # CPU temperature via MSAcpi_ThermalZoneTemperature
                try:
                    temp_info = w.MSAcpi_ThermalZoneTemperature()
                    for temp in temp_info:
                        # Convert from tenths of Kelvin to Celsius
                        celsius = (temp.CurrentTemperature / 10) - 273.15
                        temps["cpu"].append({
                            "label": "CPU",
                            "current": round(celsius, 1),
                            "high": 85,
                            "critical": 100
                        })
                        temps["available"] = True
                except:
                    pass
                
                # Try Open Hardware Monitor WMI (if installed)
                try:
                    w_ohm = wmi.WMI(namespace="root\\OpenHardwareMonitor")
                    sensors = w_ohm.Sensor()
                    for sensor in sensors:
                        if sensor.SensorType == 'Temperature':
                            temp_info = {
                                "label": sensor.Name,
                                "current": round(sensor.Value, 1),
                                "high": 85,
                                "critical": 100
                            }
                            if 'CPU' in sensor.Name:
                                temps["cpu"].append(temp_info)
                                temps["available"] = True
                            elif 'GPU' in sensor.Name:
                                temps["gpu"].append(temp_info)
                                temps["available"] = True
                except:
                    pass
                    
            except ImportError:
                pass
            
            # Disk temperatures via S.M.A.R.T (using PowerShell)
            try:
                ps_cmd = '''
                Get-PhysicalDisk | ForEach-Object {
                    $disk = $_
                    $smart = Get-StorageReliabilityCounter -PhysicalDisk $disk -ErrorAction SilentlyContinue
                    if ($smart) {
                        [PSCustomObject]@{
                            Name = $disk.FriendlyName
                            MediaType = $disk.MediaType
                            Temperature = $smart.Temperature
                        }
                    }
                } | ConvertTo-Json
                '''
                result = subprocess.run(
                    ["powershell", "-Command", ps_cmd],
                    capture_output=True, text=True, timeout=10
                )
                if result.returncode == 0 and result.stdout.strip():
                    disk_data = json.loads(result.stdout)
                    if not isinstance(disk_data, list):
                        disk_data = [disk_data]
                    for disk in disk_data:
                        if disk.get('Temperature'):
                            temps["disks"].append({
                                "label": disk.get('Name', 'Disk'),
                                "type": disk.get('MediaType', 'Unknown'),
                                "current": disk.get('Temperature'),
                                "high": 50,
                                "critical": 60
                            })
                            temps["available"] = True
            except:
                pass
                
        except Exception as e:
            log_action("ERROR", "hardware", "get_temperatures", str(e), "error")
        
        return temps
    
    @staticmethod
    def get_power_plans() -> Dict[str, Any]:
        """Get available power plans and current active plan"""
        result = {"plans": [], "active": None, "success": True}
        
        try:
            # Get all power plans
            ps_cmd = 'powercfg /list'
            proc = subprocess.run(ps_cmd, shell=True, capture_output=True, text=True, timeout=10)
            
            if proc.returncode == 0:
                lines = proc.stdout.strip().split('\n')
                for line in lines:
                    if 'GUID' in line:
                        # Parse: Power Scheme GUID: xxx-xxx  (Name) *
                        parts = line.split('GUID:')
                        if len(parts) > 1:
                            guid_part = parts[1].strip()
                            guid = guid_part.split()[0]
                            
                            # Extract name between parentheses
                            name_start = line.find('(')
                            name_end = line.find(')')
                            name = line[name_start+1:name_end] if name_start > -1 and name_end > -1 else guid
                            
                            is_active = '*' in line
                            plan = {
                                "guid": guid,
                                "name": name,
                                "active": is_active
                            }
                            result["plans"].append(plan)
                            if is_active:
                                result["active"] = plan
                                
            log_action("INFO", "hardware", "get_power_plans", f"Found {len(result['plans'])} plans")
            
        except Exception as e:
            result["success"] = False
            result["error"] = str(e)
            log_action("ERROR", "hardware", "get_power_plans", str(e), "error")
        
        return result
    
    @staticmethod
    def set_power_plan(guid: str) -> Dict[str, Any]:
        """Set active power plan"""
        try:
            result = subprocess.run(
                f'powercfg /setactive {guid}',
                shell=True, capture_output=True, text=True, timeout=10
            )
            
            if result.returncode == 0:
                log_action("INFO", "hardware", "set_power_plan", f"Activated plan {guid}", "success")
                return {"success": True, "message": "Power plan activated"}
            else:
                return {"success": False, "message": result.stderr or "Failed to set power plan"}
                
        except Exception as e:
            log_action("ERROR", "hardware", "set_power_plan", str(e), "error")
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def get_power_settings() -> Dict[str, Any]:
        """Get current power settings"""
        settings = {
            "hibernate_enabled": False,
            "sleep_enabled": True,
            "fast_startup_enabled": True
        }
        
        try:
            # Check hibernate status
            result = subprocess.run(
                'powercfg /availablesleepstates',
                shell=True, capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                output = result.stdout.lower()
                settings["hibernate_enabled"] = 'hibernate' in output and 'not available' not in output
                settings["sleep_enabled"] = 'standby' in output or 'sleep' in output
                
        except Exception as e:
            log_action("ERROR", "hardware", "get_power_settings", str(e), "error")
        
        return settings
    
    @staticmethod
    def toggle_hibernate(enable: bool) -> Dict[str, Any]:
        """Enable or disable hibernation"""
        try:
            cmd = f'powercfg /hibernate {"on" if enable else "off"}'
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
            
            action = "enabled" if enable else "disabled"
            if result.returncode == 0:
                log_action("INFO", "hardware", "toggle_hibernate", f"Hibernate {action}", "success")
                return {"success": True, "message": f"Hibernation {action}"}
            else:
                return {"success": False, "message": result.stderr or "Failed"}
                
        except Exception as e:
            log_action("ERROR", "hardware", "toggle_hibernate", str(e), "error")
            return {"success": False, "message": str(e)}
    
    @staticmethod
    def get_detailed_hardware() -> Dict[str, Any]:
        """Get detailed hardware information"""
        hardware = {
            "cpu": {},
            "motherboard": {},
            "ram": {"total_slots": 0, "used_slots": 0, "modules": []},
            "gpu": [],
            "storage": []
        }
        
        try:
            import wmi
            c = wmi.WMI()
            
            # CPU Info
            for cpu in c.Win32_Processor():
                hardware["cpu"] = {
                    "name": cpu.Name.strip(),
                    "manufacturer": cpu.Manufacturer,
                    "cores": cpu.NumberOfCores,
                    "threads": cpu.NumberOfLogicalProcessors,
                    "max_clock": f"{cpu.MaxClockSpeed} MHz",
                    "socket": cpu.SocketDesignation,
                    "architecture": "x64" if cpu.AddressWidth == 64 else "x86",
                    "l2_cache": f"{(cpu.L2CacheSize or 0) / 1024:.1f} MB",
                    "l3_cache": f"{(cpu.L3CacheSize or 0) / 1024:.1f} MB"
                }
            
            # Motherboard Info
            for board in c.Win32_BaseBoard():
                hardware["motherboard"] = {
                    "manufacturer": board.Manufacturer,
                    "product": board.Product,
                    "serial": board.SerialNumber if board.SerialNumber != "To Be Filled By O.E.M." else "N/A"
                }
            
            # BIOS Info
            for bios in c.Win32_BIOS():
                hardware["motherboard"]["bios_version"] = bios.SMBIOSBIOSVersion
                hardware["motherboard"]["bios_date"] = bios.ReleaseDate.split('.')[0] if bios.ReleaseDate else "N/A"
            
            # RAM Info
            for slot in c.Win32_PhysicalMemoryArray():
                hardware["ram"]["total_slots"] = slot.MemoryDevices or 0
            
            for mem in c.Win32_PhysicalMemory():
                hardware["ram"]["used_slots"] += 1
                module = {
                    "bank": mem.BankLabel or mem.DeviceLocator,
                    "capacity": f"{int(mem.Capacity) // (1024**3)} GB",
                    "speed": f"{mem.Speed} MHz" if mem.Speed else "N/A",
                    "manufacturer": mem.Manufacturer.strip() if mem.Manufacturer else "N/A",
                    "part_number": mem.PartNumber.strip() if mem.PartNumber else "N/A",
                    "type": HardwareService._get_ram_type(mem.SMBIOSMemoryType)
                }
                hardware["ram"]["modules"].append(module)
            
            # GPU Info
            for gpu in c.Win32_VideoController():
                gpu_info = {
                    "name": gpu.Name,
                    "adapter_ram": f"{(int(gpu.AdapterRAM) if gpu.AdapterRAM else 0) // (1024**3)} GB",
                    "driver_version": gpu.DriverVersion,
                    "driver_date": gpu.DriverDate.split('.')[0] if gpu.DriverDate else "N/A",
                    "resolution": f"{gpu.CurrentHorizontalResolution}x{gpu.CurrentVerticalResolution}" if gpu.CurrentHorizontalResolution else "N/A",
                    "refresh_rate": f"{gpu.CurrentRefreshRate} Hz" if gpu.CurrentRefreshRate else "N/A"
                }
                hardware["gpu"].append(gpu_info)
            
            # Storage Info
            for disk in c.Win32_DiskDrive():
                storage = {
                    "model": disk.Model,
                    "size": f"{int(disk.Size) // (1024**3)} GB" if disk.Size else "N/A",
                    "interface": disk.InterfaceType,
                    "serial": disk.SerialNumber.strip() if disk.SerialNumber else "N/A",
                    "partitions": disk.Partitions
                }
                hardware["storage"].append(storage)
                
            log_action("INFO", "hardware", "get_detailed_hardware", "Hardware info retrieved")
            
        except ImportError:
            log_action("WARNING", "hardware", "get_detailed_hardware", "WMI not available")
        except Exception as e:
            log_action("ERROR", "hardware", "get_detailed_hardware", str(e), "error")
        
        return hardware
    
    @staticmethod
    def _get_ram_type(smbios_type: int) -> str:
        """Convert SMBIOS memory type to string"""
        types = {
            20: "DDR", 21: "DDR2", 22: "DDR2 FB-DIMM",
            24: "DDR3", 26: "DDR4", 34: "DDR5"
        }
        return types.get(smbios_type, "Unknown")
    
    @staticmethod
    def run_benchmark() -> Dict[str, Any]:
        """Run a simple system benchmark"""
        results = {
            "cpu_score": 0,
            "memory_score": 0,
            "disk_score": 0,
            "overall_score": 0,
            "details": {}
        }
        
        try:
            import time
            import math
            
            # CPU Benchmark - Calculate prime numbers
            log_action("INFO", "hardware", "benchmark", "Starting CPU benchmark")
            start = time.perf_counter()
            primes = 0
            for num in range(2, 100000):
                if all(num % i != 0 for i in range(2, int(math.sqrt(num)) + 1)):
                    primes += 1
            cpu_time = time.perf_counter() - start
            # Score: lower time = higher score (baseline ~2 seconds = 1000 points)
            results["cpu_score"] = int(2000 / max(cpu_time, 0.1))
            results["details"]["cpu_time"] = f"{cpu_time:.2f}s"
            results["details"]["primes_found"] = primes
            
            # Memory Benchmark - Array operations
            log_action("INFO", "hardware", "benchmark", "Starting memory benchmark")
            start = time.perf_counter()
            data = list(range(1000000))
            data.sort(reverse=True)
            data.sort()
            _ = sum(data)
            mem_time = time.perf_counter() - start
            results["memory_score"] = int(500 / max(mem_time, 0.05))
            results["details"]["memory_time"] = f"{mem_time:.2f}s"
            
            # Disk Benchmark - Write and read test
            log_action("INFO", "hardware", "benchmark", "Starting disk benchmark")
            test_file = os.path.join(os.environ.get('TEMP', '.'), 'qcs_benchmark.tmp')
            test_data = b'0' * (10 * 1024 * 1024)  # 10MB
            
            # Write test
            start = time.perf_counter()
            with open(test_file, 'wb') as f:
                f.write(test_data)
            write_time = time.perf_counter() - start
            write_speed = 10 / max(write_time, 0.01)  # MB/s
            
            # Read test
            start = time.perf_counter()
            with open(test_file, 'rb') as f:
                _ = f.read()
            read_time = time.perf_counter() - start
            read_speed = 10 / max(read_time, 0.01)  # MB/s
            
            # Cleanup
            try:
                os.remove(test_file)
            except:
                pass
            
            results["disk_score"] = int((write_speed + read_speed) * 2)
            results["details"]["disk_write"] = f"{write_speed:.1f} MB/s"
            results["details"]["disk_read"] = f"{read_speed:.1f} MB/s"
            
            # Calculate overall score
            results["overall_score"] = int(
                (results["cpu_score"] * 0.4) + 
                (results["memory_score"] * 0.3) + 
                (results["disk_score"] * 0.3)
            )
            
            # Rating
            if results["overall_score"] >= 1500:
                results["rating"] = "Excellent"
            elif results["overall_score"] >= 1000:
                results["rating"] = "Good"
            elif results["overall_score"] >= 500:
                results["rating"] = "Average"
            else:
                results["rating"] = "Below Average"
            
            log_action("INFO", "hardware", "benchmark", f"Benchmark complete: {results['overall_score']} points", "success")
            
        except Exception as e:
            log_action("ERROR", "hardware", "benchmark", str(e), "error")
            results["error"] = str(e)
        
        return results
