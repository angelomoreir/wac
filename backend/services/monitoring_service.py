"""
Monitoring Service - Performance History, Alerts, Reports, Dashboard
"""
import subprocess
import os
import json
import time
import psutil
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from pathlib import Path
from backend.database import log_action, get_db_connection

# Data storage path
DATA_DIR = Path(__file__).parent.parent.parent / "database"
HISTORY_FILE = DATA_DIR / "performance_history.json"
ALERTS_FILE = DATA_DIR / "alerts.json"
WIDGETS_FILE = DATA_DIR / "dashboard_widgets.json"


class MonitoringService:
    """Service for system monitoring tasks"""
    
    # Default alert thresholds
    DEFAULT_THRESHOLDS = {
        "cpu_high": 90,
        "cpu_warning": 75,
        "ram_high": 90,
        "ram_warning": 80,
        "disk_high": 95,
        "disk_warning": 85,
        "temp_high": 80,
        "temp_warning": 70
    }
    
    # ============== PERFORMANCE HISTORY ==============
    
    @staticmethod
    def collect_performance_snapshot() -> Dict[str, Any]:
        """Collect current performance metrics"""
        snapshot = {
            "timestamp": datetime.now().isoformat(),
            "cpu_percent": psutil.cpu_percent(interval=0.5),
            "ram_percent": psutil.virtual_memory().percent,
            "ram_used_gb": round(psutil.virtual_memory().used / (1024**3), 2),
            "ram_total_gb": round(psutil.virtual_memory().total / (1024**3), 2),
            "disks": {},
            "network": {
                "bytes_sent": psutil.net_io_counters().bytes_sent,
                "bytes_recv": psutil.net_io_counters().bytes_recv
            },
            "processes": len(psutil.pids())
        }
        
        # Disk usage for all drives
        for part in psutil.disk_partitions():
            if 'fixed' in part.opts or os.name != 'nt':
                try:
                    usage = psutil.disk_usage(part.mountpoint)
                    snapshot["disks"][part.device] = {
                        "percent": usage.percent,
                        "used_gb": round(usage.used / (1024**3), 2),
                        "total_gb": round(usage.total / (1024**3), 2)
                    }
                except:
                    pass
        
        return snapshot
    
    @staticmethod
    def save_performance_snapshot(snapshot: Dict[str, Any]) -> bool:
        """Save snapshot to history file"""
        try:
            history = []
            if HISTORY_FILE.exists():
                with open(HISTORY_FILE, 'r') as f:
                    history = json.load(f)
            
            history.append(snapshot)
            
            # Keep only last 24 hours (1 snapshot per minute = 1440 entries)
            max_entries = 1440
            if len(history) > max_entries:
                history = history[-max_entries:]
            
            with open(HISTORY_FILE, 'w') as f:
                json.dump(history, f)
            
            return True
        except Exception as e:
            log_action("ERROR", "monitoring", "save_snapshot", str(e), "error")
            return False
    
    @staticmethod
    def get_performance_history(hours: int = 1) -> Dict[str, Any]:
        """Get performance history for specified hours"""
        result = {"success": False, "data": [], "summary": {}}
        
        try:
            if not HISTORY_FILE.exists():
                result["success"] = True
                result["message"] = "No history data yet"
                return result
            
            with open(HISTORY_FILE, 'r') as f:
                history = json.load(f)
            
            # Filter by time
            cutoff = datetime.now() - timedelta(hours=hours)
            filtered = []
            for entry in history:
                try:
                    ts = datetime.fromisoformat(entry["timestamp"])
                    if ts >= cutoff:
                        filtered.append(entry)
                except:
                    pass
            
            result["data"] = filtered
            
            # Calculate summary
            if filtered:
                cpu_vals = [e.get("cpu_percent", 0) for e in filtered]
                ram_vals = [e.get("ram_percent", 0) for e in filtered]
                result["summary"] = {
                    "cpu_avg": round(sum(cpu_vals) / len(cpu_vals), 1),
                    "cpu_max": max(cpu_vals),
                    "cpu_min": min(cpu_vals),
                    "ram_avg": round(sum(ram_vals) / len(ram_vals), 1),
                    "ram_max": max(ram_vals),
                    "ram_min": min(ram_vals),
                    "entries": len(filtered)
                }
            
            result["success"] = True
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def record_current_performance() -> Dict[str, Any]:
        """Record current performance to history"""
        result = {"success": False}
        try:
            snapshot = MonitoringService.collect_performance_snapshot()
            MonitoringService.save_performance_snapshot(snapshot)
            
            # Check for alerts
            MonitoringService.check_and_create_alerts(snapshot)
            
            result["success"] = True
            result["snapshot"] = snapshot
        except Exception as e:
            result["error"] = str(e)
        return result
    
    # ============== ALERTS ==============
    
    @staticmethod
    def get_alert_thresholds() -> Dict[str, Any]:
        """Get current alert thresholds"""
        thresholds = MonitoringService.DEFAULT_THRESHOLDS.copy()
        
        # Try to load custom thresholds from DB
        try:
            conn = get_db_connection()
            cursor = conn.execute("SELECT key, value FROM settings WHERE key LIKE 'alert_%'")
            for row in cursor.fetchall():
                key = row[0].replace("alert_", "")
                thresholds[key] = int(row[1])
            conn.close()
        except:
            pass
        
        return {"success": True, "thresholds": thresholds}
    
    @staticmethod
    def set_alert_threshold(key: str, value: int) -> Dict[str, Any]:
        """Set an alert threshold"""
        result = {"success": False}
        try:
            conn = get_db_connection()
            conn.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                (f"alert_{key}", str(value))
            )
            conn.commit()
            conn.close()
            result["success"] = True
            result["message"] = f"Threshold {key} set to {value}"
            log_action("INFO", "monitoring", "set_threshold", f"{key}={value}")
        except Exception as e:
            result["error"] = str(e)
        return result
    
    @staticmethod
    def check_and_create_alerts(snapshot: Dict[str, Any]) -> List[Dict]:
        """Check snapshot against thresholds and create alerts"""
        alerts = []
        thresholds = MonitoringService.get_alert_thresholds()["thresholds"]
        
        # CPU check
        cpu = snapshot.get("cpu_percent", 0)
        if cpu >= thresholds["cpu_high"]:
            alerts.append({"type": "cpu", "level": "critical", "value": cpu, "message": f"CPU crítico: {cpu}%"})
        elif cpu >= thresholds["cpu_warning"]:
            alerts.append({"type": "cpu", "level": "warning", "value": cpu, "message": f"CPU elevado: {cpu}%"})
        
        # RAM check
        ram = snapshot.get("ram_percent", 0)
        if ram >= thresholds["ram_high"]:
            alerts.append({"type": "ram", "level": "critical", "value": ram, "message": f"RAM crítica: {ram}%"})
        elif ram >= thresholds["ram_warning"]:
            alerts.append({"type": "ram", "level": "warning", "value": ram, "message": f"RAM elevada: {ram}%"})
        
        # Disk check
        for disk, info in snapshot.get("disks", {}).items():
            pct = info.get("percent", 0)
            if pct >= thresholds["disk_high"]:
                alerts.append({"type": "disk", "level": "critical", "value": pct, "disk": disk, "message": f"Disco {disk} crítico: {pct}%"})
            elif pct >= thresholds["disk_warning"]:
                alerts.append({"type": "disk", "level": "warning", "value": pct, "disk": disk, "message": f"Disco {disk} quase cheio: {pct}%"})
        
        # Save alerts if any
        if alerts:
            MonitoringService._save_alerts(alerts)
        
        return alerts
    
    @staticmethod
    def _save_alerts(new_alerts: List[Dict]) -> None:
        """Save new alerts to file"""
        try:
            alerts = []
            if ALERTS_FILE.exists():
                with open(ALERTS_FILE, 'r') as f:
                    alerts = json.load(f)
            
            timestamp = datetime.now().isoformat()
            for alert in new_alerts:
                alert["timestamp"] = timestamp
                alert["read"] = False
                alerts.append(alert)
            
            # Keep last 100 alerts
            alerts = alerts[-100:]
            
            with open(ALERTS_FILE, 'w') as f:
                json.dump(alerts, f)
                
        except Exception as e:
            log_action("ERROR", "monitoring", "save_alerts", str(e), "error")
    
    @staticmethod
    def get_alerts(unread_only: bool = False) -> Dict[str, Any]:
        """Get all alerts"""
        result = {"success": True, "alerts": []}
        try:
            if ALERTS_FILE.exists():
                with open(ALERTS_FILE, 'r') as f:
                    alerts = json.load(f)
                
                if unread_only:
                    alerts = [a for a in alerts if not a.get("read", True)]
                
                result["alerts"] = alerts[-50:]  # Last 50
                result["unread_count"] = len([a for a in alerts if not a.get("read", True)])
        except Exception as e:
            result["error"] = str(e)
        return result
    
    @staticmethod
    def mark_alerts_read() -> Dict[str, Any]:
        """Mark all alerts as read"""
        result = {"success": False}
        try:
            if ALERTS_FILE.exists():
                with open(ALERTS_FILE, 'r') as f:
                    alerts = json.load(f)
                
                for alert in alerts:
                    alert["read"] = True
                
                with open(ALERTS_FILE, 'w') as f:
                    json.dump(alerts, f)
            
            result["success"] = True
        except Exception as e:
            result["error"] = str(e)
        return result
    
    @staticmethod
    def clear_alerts() -> Dict[str, Any]:
        """Clear all alerts"""
        result = {"success": False}
        try:
            with open(ALERTS_FILE, 'w') as f:
                json.dump([], f)
            result["success"] = True
        except Exception as e:
            result["error"] = str(e)
        return result
    
    # ============== PDF REPORTS ==============
    
    @staticmethod
    def generate_system_report() -> Dict[str, Any]:
        """Generate a comprehensive system report"""
        result = {"success": False, "report": {}}
        
        try:
            report = {
                "generated_at": datetime.now().isoformat(),
                "system": {},
                "performance": {},
                "disks": [],
                "network": {},
                "processes": {},
                "alerts_summary": {}
            }
            
            # System info
            import platform
            report["system"] = {
                "hostname": platform.node(),
                "os": f"{platform.system()} {platform.release()}",
                "os_version": platform.version(),
                "architecture": platform.machine(),
                "processor": platform.processor(),
                "python_version": platform.python_version(),
                "boot_time": datetime.fromtimestamp(psutil.boot_time()).isoformat()
            }
            
            # Current performance
            cpu_freq = psutil.cpu_freq()
            report["performance"] = {
                "cpu_percent": psutil.cpu_percent(interval=1),
                "cpu_count_logical": psutil.cpu_count(),
                "cpu_count_physical": psutil.cpu_count(logical=False),
                "cpu_freq_current": round(cpu_freq.current, 0) if cpu_freq else 0,
                "cpu_freq_max": round(cpu_freq.max, 0) if cpu_freq else 0,
                "ram_total_gb": round(psutil.virtual_memory().total / (1024**3), 2),
                "ram_used_gb": round(psutil.virtual_memory().used / (1024**3), 2),
                "ram_percent": psutil.virtual_memory().percent,
                "swap_total_gb": round(psutil.swap_memory().total / (1024**3), 2),
                "swap_used_gb": round(psutil.swap_memory().used / (1024**3), 2),
                "swap_percent": psutil.swap_memory().percent
            }
            
            # Disk info
            for part in psutil.disk_partitions():
                try:
                    usage = psutil.disk_usage(part.mountpoint)
                    report["disks"].append({
                        "device": part.device,
                        "mountpoint": part.mountpoint,
                        "fstype": part.fstype,
                        "total_gb": round(usage.total / (1024**3), 2),
                        "used_gb": round(usage.used / (1024**3), 2),
                        "free_gb": round(usage.free / (1024**3), 2),
                        "percent": usage.percent
                    })
                except:
                    pass
            
            # Network
            net_io = psutil.net_io_counters()
            report["network"] = {
                "bytes_sent_gb": round(net_io.bytes_sent / (1024**3), 2),
                "bytes_recv_gb": round(net_io.bytes_recv / (1024**3), 2),
                "packets_sent": net_io.packets_sent,
                "packets_recv": net_io.packets_recv,
                "errors_in": net_io.errin,
                "errors_out": net_io.errout
            }
            
            # Top processes
            procs = []
            for p in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                try:
                    procs.append(p.info)
                except:
                    pass
            procs.sort(key=lambda x: x.get('cpu_percent', 0) or 0, reverse=True)
            report["processes"] = {
                "total": len(procs),
                "top_cpu": procs[:10],
                "top_memory": sorted(procs, key=lambda x: x.get('memory_percent', 0) or 0, reverse=True)[:10]
            }
            
            # Alerts summary
            alerts_data = MonitoringService.get_alerts()
            if alerts_data.get("alerts"):
                alerts = alerts_data["alerts"]
                report["alerts_summary"] = {
                    "total": len(alerts),
                    "critical": len([a for a in alerts if a.get("level") == "critical"]),
                    "warning": len([a for a in alerts if a.get("level") == "warning"]),
                    "recent": alerts[-5:]
                }
            
            # Performance history summary
            history = MonitoringService.get_performance_history(hours=24)
            if history.get("summary"):
                report["performance_24h"] = history["summary"]
            
            result["report"] = report
            result["success"] = True
            log_action("INFO", "monitoring", "generate_report", "Report generated")
            
        except Exception as e:
            result["error"] = str(e)
            log_action("ERROR", "monitoring", "generate_report", str(e), "error")
        
        return result
    
    @staticmethod
    def export_report_html(report: Dict) -> str:
        """Generate HTML report that can be printed/saved as PDF"""
        html = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>QCS System Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; color: #333; }}
        h1 {{ color: #1e40af; border-bottom: 2px solid #1e40af; padding-bottom: 10px; }}
        h2 {{ color: #3b82f6; margin-top: 30px; }}
        .section {{ margin: 20px 0; padding: 15px; background: #f8fafc; border-radius: 8px; }}
        table {{ width: 100%; border-collapse: collapse; margin: 10px 0; }}
        th, td {{ padding: 8px 12px; text-align: left; border-bottom: 1px solid #e2e8f0; }}
        th {{ background: #e2e8f0; }}
        .metric {{ display: inline-block; margin: 10px; padding: 15px; background: #fff; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
        .metric-value {{ font-size: 24px; font-weight: bold; color: #1e40af; }}
        .metric-label {{ font-size: 12px; color: #666; }}
        .critical {{ color: #dc2626; }}
        .warning {{ color: #f59e0b; }}
        .good {{ color: #10b981; }}
        .footer {{ margin-top: 40px; text-align: center; color: #666; font-size: 12px; }}
    </style>
</head>
<body>
    <h1>🖥️ QCS - Relatório do Sistema</h1>
    <p>Gerado em: {report.get("generated_at", "")[:19].replace("T", " ")}</p>
    
    <h2>📋 Informação do Sistema</h2>
    <div class="section">
        <table>
            <tr><th>Hostname</th><td>{report.get("system", {}).get("hostname", "N/A")}</td></tr>
            <tr><th>Sistema Operativo</th><td>{report.get("system", {}).get("os", "N/A")}</td></tr>
            <tr><th>Arquitetura</th><td>{report.get("system", {}).get("architecture", "N/A")}</td></tr>
            <tr><th>Processador</th><td>{report.get("system", {}).get("processor", "N/A")}</td></tr>
            <tr><th>Último Boot</th><td>{report.get("system", {}).get("boot_time", "N/A")[:19].replace("T", " ")}</td></tr>
        </table>
    </div>
    
    <h2>⚡ Performance Atual</h2>
    <div class="section">
        <div class="metric">
            <div class="metric-value">{report.get("performance", {}).get("cpu_percent", 0)}%</div>
            <div class="metric-label">CPU</div>
        </div>
        <div class="metric">
            <div class="metric-value">{report.get("performance", {}).get("ram_percent", 0)}%</div>
            <div class="metric-label">RAM ({report.get("performance", {}).get("ram_used_gb", 0)} / {report.get("performance", {}).get("ram_total_gb", 0)} GB)</div>
        </div>
        <div class="metric">
            <div class="metric-value">{report.get("performance", {}).get("cpu_count_logical", 0)}</div>
            <div class="metric-label">CPU Cores</div>
        </div>
        <div class="metric">
            <div class="metric-value">{report.get("performance", {}).get("cpu_freq_current", 0)} MHz</div>
            <div class="metric-label">CPU Freq</div>
        </div>
    </div>
    
    <h2>💾 Discos</h2>
    <div class="section">
        <table>
            <tr><th>Disco</th><th>Total</th><th>Usado</th><th>Livre</th><th>%</th></tr>
'''
        for disk in report.get("disks", []):
            pct_class = "critical" if disk["percent"] > 90 else "warning" if disk["percent"] > 75 else "good"
            html += f'''<tr>
                <td>{disk["device"]}</td>
                <td>{disk["total_gb"]} GB</td>
                <td>{disk["used_gb"]} GB</td>
                <td>{disk["free_gb"]} GB</td>
                <td class="{pct_class}">{disk["percent"]}%</td>
            </tr>'''
        
        html += f'''
        </table>
    </div>
    
    <h2>🌐 Rede</h2>
    <div class="section">
        <div class="metric">
            <div class="metric-value">{report.get("network", {}).get("bytes_sent_gb", 0)} GB</div>
            <div class="metric-label">Enviados</div>
        </div>
        <div class="metric">
            <div class="metric-value">{report.get("network", {}).get("bytes_recv_gb", 0)} GB</div>
            <div class="metric-label">Recebidos</div>
        </div>
    </div>
    
    <h2>📊 Processos</h2>
    <div class="section">
        <p>Total de processos: <strong>{report.get("processes", {}).get("total", 0)}</strong></p>
        <h4>Top CPU:</h4>
        <table>
            <tr><th>PID</th><th>Nome</th><th>CPU %</th><th>RAM %</th></tr>
'''
        for proc in report.get("processes", {}).get("top_cpu", [])[:5]:
            html += f'''<tr>
                <td>{proc.get("pid", "")}</td>
                <td>{proc.get("name", "")}</td>
                <td>{proc.get("cpu_percent", 0):.1f}%</td>
                <td>{proc.get("memory_percent", 0):.1f}%</td>
            </tr>'''
        
        html += f'''
        </table>
    </div>
    
    <div class="footer">
        <p>QCS - QuantumCare Suite | Relatório gerado automaticamente</p>
    </div>
</body>
</html>'''
        
        return html
    
    # ============== DASHBOARD WIDGETS ==============
    
    @staticmethod
    def get_dashboard_widgets() -> Dict[str, Any]:
        """Get dashboard widget configuration"""
        default_widgets = [
            {"id": "cpu_gauge", "type": "gauge", "title": "CPU", "enabled": True, "position": 0, "size": "small"},
            {"id": "ram_gauge", "type": "gauge", "title": "RAM", "enabled": True, "position": 1, "size": "small"},
            {"id": "disk_gauge", "type": "gauge", "title": "Disco", "enabled": True, "position": 2, "size": "small"},
            {"id": "cpu_chart", "type": "chart", "title": "CPU History", "enabled": True, "position": 3, "size": "large"},
            {"id": "ram_chart", "type": "chart", "title": "RAM History", "enabled": True, "position": 4, "size": "large"},
            {"id": "alerts", "type": "list", "title": "Alertas", "enabled": True, "position": 5, "size": "medium"},
            {"id": "processes", "type": "table", "title": "Top Processos", "enabled": True, "position": 6, "size": "medium"},
            {"id": "network", "type": "stats", "title": "Rede", "enabled": False, "position": 7, "size": "small"},
            {"id": "uptime", "type": "info", "title": "Uptime", "enabled": True, "position": 8, "size": "small"},
        ]
        
        result = {"success": True, "widgets": default_widgets}
        
        try:
            if WIDGETS_FILE.exists():
                with open(WIDGETS_FILE, 'r') as f:
                    result["widgets"] = json.load(f)
        except:
            pass
        
        return result
    
    @staticmethod
    def save_dashboard_widgets(widgets: List[Dict]) -> Dict[str, Any]:
        """Save dashboard widget configuration"""
        result = {"success": False}
        try:
            with open(WIDGETS_FILE, 'w') as f:
                json.dump(widgets, f)
            result["success"] = True
            log_action("INFO", "monitoring", "save_widgets", f"Saved {len(widgets)} widgets")
        except Exception as e:
            result["error"] = str(e)
        return result
    
    @staticmethod
    def toggle_widget(widget_id: str, enabled: bool) -> Dict[str, Any]:
        """Toggle a specific widget"""
        result = {"success": False}
        try:
            widgets_data = MonitoringService.get_dashboard_widgets()
            widgets = widgets_data["widgets"]
            
            for w in widgets:
                if w["id"] == widget_id:
                    w["enabled"] = enabled
                    break
            
            MonitoringService.save_dashboard_widgets(widgets)
            result["success"] = True
            result["message"] = f"Widget {widget_id} {'enabled' if enabled else 'disabled'}"
        except Exception as e:
            result["error"] = str(e)
        return result
    
    @staticmethod
    def get_live_stats() -> Dict[str, Any]:
        """Get live stats for dashboard"""
        result = {"success": True}
        
        try:
            result["cpu"] = psutil.cpu_percent(interval=0.1)
            result["ram"] = psutil.virtual_memory().percent
            result["ram_used"] = round(psutil.virtual_memory().used / (1024**3), 2)
            result["ram_total"] = round(psutil.virtual_memory().total / (1024**3), 2)
            
            # Primary disk
            try:
                disk = psutil.disk_usage('/')
                result["disk"] = disk.percent
                result["disk_used"] = round(disk.used / (1024**3), 2)
                result["disk_total"] = round(disk.total / (1024**3), 2)
            except:
                disk = psutil.disk_usage('C:\\')
                result["disk"] = disk.percent
                result["disk_used"] = round(disk.used / (1024**3), 2)
                result["disk_total"] = round(disk.total / (1024**3), 2)
            
            # Uptime
            boot = datetime.fromtimestamp(psutil.boot_time())
            uptime = datetime.now() - boot
            result["uptime_seconds"] = int(uptime.total_seconds())
            result["uptime_str"] = f"{uptime.days}d {uptime.seconds // 3600}h {(uptime.seconds % 3600) // 60}m"
            
            # Network
            net = psutil.net_io_counters()
            result["net_sent"] = round(net.bytes_sent / (1024**3), 2)
            result["net_recv"] = round(net.bytes_recv / (1024**3), 2)
            
            # Process count
            result["processes"] = len(psutil.pids())
            
            # Unread alerts
            alerts = MonitoringService.get_alerts(unread_only=True)
            result["unread_alerts"] = alerts.get("unread_count", 0)
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
