"""
Reports & Analysis Service - Benchmarks, Comparison, Export, Scheduled Reports
"""
import subprocess
import os
import json
import csv
import time
import hashlib
import psutil
import platform
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime
from typing import Dict, Any, List, Optional
from pathlib import Path
from backend.database import log_action

DATA_DIR = Path(__file__).parent.parent.parent / "database"
REPORTS_DIR = DATA_DIR / "reports"
BENCHMARKS_FILE = DATA_DIR / "benchmarks.json"
SNAPSHOTS_FILE = DATA_DIR / "performance_snapshots.json"
EMAIL_CONFIG_FILE = DATA_DIR / "email_config.json"


class ReportsService:
    """Service for benchmarks, reports and data export"""
    
    # ============== BENCHMARK SUITE ==============
    
    @staticmethod
    def run_cpu_benchmark() -> Dict[str, Any]:
        """Run CPU benchmark - calculate prime numbers"""
        result = {"success": False, "test": "CPU", "score": 0}
        
        try:
            def is_prime(n):
                if n < 2: return False
                for i in range(2, int(n**0.5) + 1):
                    if n % i == 0: return False
                return True
            
            # Count primes up to limit in fixed time
            start = time.perf_counter()
            count = 0
            n = 2
            while time.perf_counter() - start < 5:  # 5 seconds test
                if is_prime(n): count += 1
                n += 1
            
            elapsed = time.perf_counter() - start
            result["primes_found"] = count
            result["numbers_tested"] = n
            result["time_seconds"] = round(elapsed, 2)
            result["score"] = int(count / elapsed * 100)  # Primes per second * 100
            result["success"] = True
            
            log_action("INFO", "reports", "cpu_benchmark", f"Score: {result['score']}")
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def run_ram_benchmark() -> Dict[str, Any]:
        """Run RAM benchmark - memory allocation and access speed"""
        result = {"success": False, "test": "RAM", "score": 0}
        
        try:
            # Test 1: Allocation speed
            size_mb = 100
            start = time.perf_counter()
            data = bytearray(size_mb * 1024 * 1024)
            alloc_time = time.perf_counter() - start
            
            # Test 2: Write speed
            start = time.perf_counter()
            for i in range(0, len(data), 4096):
                data[i] = 0xFF
            write_time = time.perf_counter() - start
            
            # Test 3: Read speed
            start = time.perf_counter()
            checksum = 0
            for i in range(0, len(data), 4096):
                checksum += data[i]
            read_time = time.perf_counter() - start
            
            del data
            
            result["size_mb"] = size_mb
            result["alloc_time_ms"] = round(alloc_time * 1000, 2)
            result["write_speed_mbps"] = round(size_mb / write_time, 2) if write_time > 0 else 0
            result["read_speed_mbps"] = round(size_mb / read_time, 2) if read_time > 0 else 0
            result["score"] = int((result["write_speed_mbps"] + result["read_speed_mbps"]) * 10)
            result["success"] = True
            
            log_action("INFO", "reports", "ram_benchmark", f"Score: {result['score']}")
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def run_disk_benchmark(test_size_mb: int = 50) -> Dict[str, Any]:
        """Run Disk benchmark - read/write speed test"""
        result = {"success": False, "test": "Disk", "score": 0}
        
        try:
            REPORTS_DIR.mkdir(parents=True, exist_ok=True)
            test_file = REPORTS_DIR / "benchmark_test.tmp"
            data = os.urandom(test_size_mb * 1024 * 1024)
            
            # Write test
            start = time.perf_counter()
            with open(test_file, 'wb') as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            write_time = time.perf_counter() - start
            
            # Read test
            start = time.perf_counter()
            with open(test_file, 'rb') as f:
                _ = f.read()
            read_time = time.perf_counter() - start
            
            # Cleanup
            test_file.unlink()
            
            result["size_mb"] = test_size_mb
            result["write_speed_mbps"] = round(test_size_mb / write_time, 2) if write_time > 0 else 0
            result["read_speed_mbps"] = round(test_size_mb / read_time, 2) if read_time > 0 else 0
            result["write_time_ms"] = round(write_time * 1000, 2)
            result["read_time_ms"] = round(read_time * 1000, 2)
            result["score"] = int((result["write_speed_mbps"] + result["read_speed_mbps"]) / 2)
            result["success"] = True
            
            log_action("INFO", "reports", "disk_benchmark", f"Score: {result['score']}")
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def run_full_benchmark() -> Dict[str, Any]:
        """Run complete benchmark suite"""
        result = {"success": False, "benchmarks": {}, "total_score": 0}
        
        try:
            result["timestamp"] = datetime.now().isoformat()
            result["system"] = {
                "cpu": platform.processor(),
                "ram_gb": round(psutil.virtual_memory().total / (1024**3), 2),
                "os": platform.system() + " " + platform.release()
            }
            
            # Run all benchmarks
            cpu = ReportsService.run_cpu_benchmark()
            ram = ReportsService.run_ram_benchmark()
            disk = ReportsService.run_disk_benchmark()
            
            result["benchmarks"]["cpu"] = cpu
            result["benchmarks"]["ram"] = ram
            result["benchmarks"]["disk"] = disk
            
            # Calculate total score
            scores = [b.get("score", 0) for b in [cpu, ram, disk] if b.get("success")]
            result["total_score"] = sum(scores)
            result["average_score"] = round(sum(scores) / len(scores)) if scores else 0
            
            # Save benchmark history
            ReportsService._save_benchmark(result)
            result["success"] = True
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def _save_benchmark(benchmark: Dict) -> None:
        """Save benchmark to history"""
        try:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            history = []
            if BENCHMARKS_FILE.exists():
                history = json.loads(BENCHMARKS_FILE.read_text())
            history.append(benchmark)
            history = history[-50:]  # Keep last 50
            BENCHMARKS_FILE.write_text(json.dumps(history, indent=2))
        except: pass
    
    @staticmethod
    def get_benchmark_history() -> Dict[str, Any]:
        """Get benchmark history"""
        result = {"success": True, "benchmarks": []}
        try:
            if BENCHMARKS_FILE.exists():
                result["benchmarks"] = json.loads(BENCHMARKS_FILE.read_text())
        except Exception as e:
            result["error"] = str(e)
        return result
    
    # ============== PERFORMANCE COMPARISON ==============
    
    @staticmethod
    def create_snapshot(name: str = None) -> Dict[str, Any]:
        """Create a performance snapshot for later comparison"""
        result = {"success": False}
        
        try:
            snapshot = {
                "id": hashlib.md5(str(time.time()).encode()).hexdigest()[:8],
                "name": name or f"Snapshot {datetime.now().strftime('%Y-%m-%d %H:%M')}",
                "timestamp": datetime.now().isoformat(),
                "metrics": {
                    "cpu_percent": psutil.cpu_percent(interval=1),
                    "ram_percent": psutil.virtual_memory().percent,
                    "ram_available_gb": round(psutil.virtual_memory().available / (1024**3), 2),
                    "disk_percent": psutil.disk_usage('/').percent,
                    "disk_free_gb": round(psutil.disk_usage('/').free / (1024**3), 2),
                    "boot_time": psutil.boot_time(),
                    "process_count": len(psutil.pids()),
                    "startup_items": ReportsService._count_startup_items(),
                    "services_running": ReportsService._count_services()
                }
            }
            
            # Run quick benchmark
            cpu_bench = ReportsService.run_cpu_benchmark()
            snapshot["benchmark_score"] = cpu_bench.get("score", 0)
            
            # Save snapshot
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            snapshots = []
            if SNAPSHOTS_FILE.exists():
                snapshots = json.loads(SNAPSHOTS_FILE.read_text())
            snapshots.append(snapshot)
            snapshots = snapshots[-20:]  # Keep last 20
            SNAPSHOTS_FILE.write_text(json.dumps(snapshots, indent=2))
            
            result["success"] = True
            result["snapshot"] = snapshot
            log_action("INFO", "reports", "create_snapshot", snapshot["name"])
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def _count_startup_items() -> int:
        try:
            proc = subprocess.run(["powershell", "-Command", "(Get-CimInstance Win32_StartupCommand).Count"],
                                capture_output=True, text=True, timeout=10)
            return int(proc.stdout.strip()) if proc.returncode == 0 else 0
        except: return 0
    
    @staticmethod
    def _count_services() -> int:
        try:
            return len([s for s in psutil.win_service_iter() if s.status() == 'running'])
        except: return 0
    
    @staticmethod
    def get_snapshots() -> Dict[str, Any]:
        """Get all snapshots"""
        result = {"success": True, "snapshots": []}
        try:
            if SNAPSHOTS_FILE.exists():
                result["snapshots"] = json.loads(SNAPSHOTS_FILE.read_text())
        except Exception as e:
            result["error"] = str(e)
        return result
    
    @staticmethod
    def compare_snapshots(id1: str, id2: str) -> Dict[str, Any]:
        """Compare two snapshots"""
        result = {"success": False, "comparison": {}}
        
        try:
            snapshots = []
            if SNAPSHOTS_FILE.exists():
                snapshots = json.loads(SNAPSHOTS_FILE.read_text())
            
            snap1 = next((s for s in snapshots if s["id"] == id1), None)
            snap2 = next((s for s in snapshots if s["id"] == id2), None)
            
            if not snap1 or not snap2:
                result["error"] = "Snapshot não encontrado"
                return result
            
            m1, m2 = snap1["metrics"], snap2["metrics"]
            
            result["comparison"] = {
                "before": {"name": snap1["name"], "timestamp": snap1["timestamp"]},
                "after": {"name": snap2["name"], "timestamp": snap2["timestamp"]},
                "changes": {
                    "cpu_percent": {"before": m1["cpu_percent"], "after": m2["cpu_percent"], "diff": round(m2["cpu_percent"] - m1["cpu_percent"], 2)},
                    "ram_percent": {"before": m1["ram_percent"], "after": m2["ram_percent"], "diff": round(m2["ram_percent"] - m1["ram_percent"], 2)},
                    "ram_available_gb": {"before": m1["ram_available_gb"], "after": m2["ram_available_gb"], "diff": round(m2["ram_available_gb"] - m1["ram_available_gb"], 2)},
                    "process_count": {"before": m1["process_count"], "after": m2["process_count"], "diff": m2["process_count"] - m1["process_count"]},
                    "benchmark_score": {"before": snap1.get("benchmark_score", 0), "after": snap2.get("benchmark_score", 0), "diff": snap2.get("benchmark_score", 0) - snap1.get("benchmark_score", 0)}
                }
            }
            
            # Calculate improvement score
            improvements = []
            if result["comparison"]["changes"]["cpu_percent"]["diff"] < 0: improvements.append("CPU")
            if result["comparison"]["changes"]["ram_percent"]["diff"] < 0: improvements.append("RAM")
            if result["comparison"]["changes"]["ram_available_gb"]["diff"] > 0: improvements.append("RAM Free")
            if result["comparison"]["changes"]["benchmark_score"]["diff"] > 0: improvements.append("Benchmark")
            
            result["comparison"]["improvements"] = improvements
            result["comparison"]["improved"] = len(improvements) >= 2
            result["success"] = True
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    # ============== EXPORT TO CSV/EXCEL ==============
    
    @staticmethod
    def export_performance_history(format: str = "csv") -> Dict[str, Any]:
        """Export performance history to CSV"""
        result = {"success": False}
        
        try:
            REPORTS_DIR.mkdir(parents=True, exist_ok=True)
            history_file = DATA_DIR / "performance_history.json"
            
            if not history_file.exists():
                result["error"] = "Sem dados de histórico"
                return result
            
            history = json.loads(history_file.read_text())
            
            filename = f"performance_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            filepath = REPORTS_DIR / filename
            
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["Timestamp", "CPU %", "RAM %", "Disk %", "Network In", "Network Out", "Processes"])
                for entry in history:
                    writer.writerow([
                        entry.get("timestamp", ""),
                        entry.get("cpu_percent", ""),
                        entry.get("memory_percent", ""),
                        entry.get("disk_percent", ""),
                        entry.get("network_bytes_recv", ""),
                        entry.get("network_bytes_sent", ""),
                        entry.get("process_count", "")
                    ])
            
            result["success"] = True
            result["filename"] = filename
            result["path"] = str(filepath)
            result["rows"] = len(history)
            log_action("INFO", "reports", "export_csv", filename)
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def export_benchmarks(format: str = "csv") -> Dict[str, Any]:
        """Export benchmark history to CSV"""
        result = {"success": False}
        
        try:
            REPORTS_DIR.mkdir(parents=True, exist_ok=True)
            
            if not BENCHMARKS_FILE.exists():
                result["error"] = "Sem dados de benchmark"
                return result
            
            benchmarks = json.loads(BENCHMARKS_FILE.read_text())
            
            filename = f"benchmarks_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            filepath = REPORTS_DIR / filename
            
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["Timestamp", "CPU Score", "RAM Score", "Disk Score", "Total Score"])
                for b in benchmarks:
                    writer.writerow([
                        b.get("timestamp", ""),
                        b.get("benchmarks", {}).get("cpu", {}).get("score", ""),
                        b.get("benchmarks", {}).get("ram", {}).get("score", ""),
                        b.get("benchmarks", {}).get("disk", {}).get("score", ""),
                        b.get("total_score", "")
                    ])
            
            result["success"] = True
            result["filename"] = filename
            result["path"] = str(filepath)
            result["rows"] = len(benchmarks)
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def export_system_report() -> Dict[str, Any]:
        """Export comprehensive system report"""
        result = {"success": False}
        
        try:
            REPORTS_DIR.mkdir(parents=True, exist_ok=True)
            
            report = {
                "generated": datetime.now().isoformat(),
                "system": {
                    "hostname": platform.node(),
                    "os": f"{platform.system()} {platform.release()}",
                    "cpu": platform.processor(),
                    "cpu_cores": psutil.cpu_count(),
                    "ram_total_gb": round(psutil.virtual_memory().total / (1024**3), 2)
                },
                "current_status": {
                    "cpu_percent": psutil.cpu_percent(),
                    "ram_percent": psutil.virtual_memory().percent,
                    "disk_percent": psutil.disk_usage('/').percent,
                    "uptime_hours": round((time.time() - psutil.boot_time()) / 3600, 2)
                },
                "disks": [],
                "top_processes": []
            }
            
            for part in psutil.disk_partitions():
                try:
                    usage = psutil.disk_usage(part.mountpoint)
                    report["disks"].append({
                        "device": part.device,
                        "mountpoint": part.mountpoint,
                        "total_gb": round(usage.total / (1024**3), 2),
                        "used_percent": usage.percent
                    })
                except: pass
            
            for proc in sorted(psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']), 
                             key=lambda x: x.info.get('cpu_percent', 0) or 0, reverse=True)[:10]:
                report["top_processes"].append(proc.info)
            
            filename = f"system_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            filepath = REPORTS_DIR / filename
            filepath.write_text(json.dumps(report, indent=2))
            
            result["success"] = True
            result["filename"] = filename
            result["path"] = str(filepath)
            result["report"] = report
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def get_exports() -> Dict[str, Any]:
        """List available exports"""
        result = {"success": True, "exports": []}
        try:
            REPORTS_DIR.mkdir(parents=True, exist_ok=True)
            for f in sorted(REPORTS_DIR.iterdir(), reverse=True):
                if f.suffix in ['.csv', '.json'] and not f.name.startswith('benchmark_test'):
                    result["exports"].append({
                        "filename": f.name,
                        "size_kb": round(f.stat().st_size / 1024, 2),
                        "created": datetime.fromtimestamp(f.stat().st_mtime).isoformat()
                    })
        except Exception as e:
            result["error"] = str(e)
        return result
    
    # ============== SCHEDULED REPORTS ==============
    
    @staticmethod
    def get_email_config() -> Dict[str, Any]:
        """Get email configuration"""
        result = {"success": True, "config": {}}
        try:
            if EMAIL_CONFIG_FILE.exists():
                config = json.loads(EMAIL_CONFIG_FILE.read_text())
                config["password"] = "***" if config.get("password") else ""
                result["config"] = config
        except Exception as e:
            result["error"] = str(e)
        return result
    
    @staticmethod
    def save_email_config(smtp_server: str, smtp_port: int, email: str, password: str, recipient: str) -> Dict[str, Any]:
        """Save email configuration"""
        result = {"success": False}
        try:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            config = {
                "smtp_server": smtp_server,
                "smtp_port": smtp_port,
                "email": email,
                "password": password,
                "recipient": recipient,
                "enabled": True
            }
            EMAIL_CONFIG_FILE.write_text(json.dumps(config, indent=2))
            result["success"] = True
            result["message"] = "Configuração guardada"
            log_action("INFO", "reports", "save_email_config", email)
        except Exception as e:
            result["error"] = str(e)
        return result
    
    @staticmethod
    def test_email() -> Dict[str, Any]:
        """Send test email"""
        result = {"success": False}
        try:
            if not EMAIL_CONFIG_FILE.exists():
                result["error"] = "Email não configurado"
                return result
            
            config = json.loads(EMAIL_CONFIG_FILE.read_text())
            
            msg = MIMEText(f"Teste de email do QCS\n\nData: {datetime.now()}\nHostname: {platform.node()}")
            msg['Subject'] = "QCS - Teste de Email"
            msg['From'] = config["email"]
            msg['To'] = config["recipient"]
            
            with smtplib.SMTP(config["smtp_server"], config["smtp_port"]) as server:
                server.starttls()
                server.login(config["email"], config["password"])
                server.send_message(msg)
            
            result["success"] = True
            result["message"] = f"Email enviado para {config['recipient']}"
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def send_report_email(report_type: str = "system") -> Dict[str, Any]:
        """Send report via email"""
        result = {"success": False}
        try:
            if not EMAIL_CONFIG_FILE.exists():
                result["error"] = "Email não configurado"
                return result
            
            config = json.loads(EMAIL_CONFIG_FILE.read_text())
            
            # Generate report
            if report_type == "benchmark":
                report_data = ReportsService.run_full_benchmark()
            else:
                report_data = ReportsService.export_system_report()
            
            # Create email
            msg = MIMEMultipart()
            msg['Subject'] = f"QCS - Relatório {report_type.title()} - {datetime.now().strftime('%Y-%m-%d')}"
            msg['From'] = config["email"]
            msg['To'] = config["recipient"]
            
            body = f"""Relatório QCS - {report_type.title()}
Gerado em: {datetime.now()}
Hostname: {platform.node()}

{json.dumps(report_data.get('report', report_data), indent=2)}
"""
            msg.attach(MIMEText(body, 'plain'))
            
            with smtplib.SMTP(config["smtp_server"], config["smtp_port"]) as server:
                server.starttls()
                server.login(config["email"], config["password"])
                server.send_message(msg)
            
            result["success"] = True
            result["message"] = f"Relatório enviado para {config['recipient']}"
            log_action("INFO", "reports", "send_report_email", report_type)
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
