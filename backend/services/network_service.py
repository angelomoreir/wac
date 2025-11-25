"""
Network Service - Monitor, Port Scanner, Hosts Editor, DNS Benchmark, WiFi Analyzer
"""
import subprocess
import socket
import time
import json
import psutil
from typing import Dict, Any, List
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from backend.database import log_action

HOSTS_PATH = Path(r"C:\Windows\System32\drivers\etc\hosts")

class NetworkService:
    
    # ============== NETWORK MONITOR ==============
    @staticmethod
    def get_network_stats() -> Dict[str, Any]:
        result = {"success": False, "interfaces": []}
        try:
            net_io = psutil.net_io_counters(pernic=True)
            net_if = psutil.net_if_stats()
            net_addrs = psutil.net_if_addrs()
            for iface, stats in net_io.items():
                if_info = net_if.get(iface)
                addrs = net_addrs.get(iface, [])
                ipv4 = next((a.address for a in addrs if a.family == socket.AF_INET), None)
                result["interfaces"].append({
                    "name": iface, "bytes_sent": stats.bytes_sent, "bytes_recv": stats.bytes_recv,
                    "is_up": if_info.isup if if_info else False, "speed_mbps": if_info.speed if if_info else 0, "ipv4": ipv4
                })
            total = psutil.net_io_counters()
            result["totals"] = {"bytes_sent": total.bytes_sent, "bytes_recv": total.bytes_recv}
            result["success"] = True
        except Exception as e:
            result["error"] = str(e)
        return result

    @staticmethod
    def get_network_speed() -> Dict[str, Any]:
        result = {"success": False}
        try:
            before = psutil.net_io_counters()
            time.sleep(1)
            after = psutil.net_io_counters()
            result["download_bps"] = after.bytes_recv - before.bytes_recv
            result["upload_bps"] = after.bytes_sent - before.bytes_sent
            result["download_mbps"] = round((after.bytes_recv - before.bytes_recv) * 8 / 1_000_000, 2)
            result["upload_mbps"] = round((after.bytes_sent - before.bytes_sent) * 8 / 1_000_000, 2)
            result["success"] = True
        except Exception as e:
            result["error"] = str(e)
        return result

    @staticmethod
    def get_connections_by_process() -> Dict[str, Any]:
        result = {"success": False, "processes": []}
        try:
            connections = psutil.net_connections(kind='inet')
            process_data = {}
            for conn in connections:
                if conn.pid:
                    try:
                        proc = psutil.Process(conn.pid)
                        if conn.pid not in process_data:
                            process_data[conn.pid] = {"pid": conn.pid, "name": proc.name(), "connections": []}
                        process_data[conn.pid]["connections"].append({
                            "local": f"{conn.laddr.ip}:{conn.laddr.port}" if conn.laddr else "",
                            "remote": f"{conn.raddr.ip}:{conn.raddr.port}" if conn.raddr else "",
                            "status": conn.status
                        })
                    except: pass
            result["processes"] = sorted(process_data.values(), key=lambda x: len(x["connections"]), reverse=True)
            result["success"] = True
        except Exception as e:
            result["error"] = str(e)
        return result

    # ============== PORT SCANNER ==============
    SERVICES = {21:"FTP",22:"SSH",23:"Telnet",25:"SMTP",53:"DNS",80:"HTTP",110:"POP3",135:"RPC",139:"NetBIOS",143:"IMAP",443:"HTTPS",445:"SMB",1433:"MSSQL",3306:"MySQL",3389:"RDP",5432:"PostgreSQL",8080:"HTTP-Alt"}

    @staticmethod
    def get_open_ports() -> Dict[str, Any]:
        result = {"success": False, "ports": []}
        try:
            connections = psutil.net_connections(kind='inet')
            ports_data = {}
            for conn in connections:
                if conn.status == 'LISTEN' and conn.laddr:
                    port = conn.laddr.port
                    key = f"{conn.laddr.ip}:{port}"
                    if key not in ports_data:
                        proc_name = ""
                        try: proc_name = psutil.Process(conn.pid).name() if conn.pid else ""
                        except: pass
                        ports_data[key] = {"port": port, "ip": conn.laddr.ip, "pid": conn.pid, "process": proc_name, "service": NetworkService.SERVICES.get(port, "")}
            result["ports"] = sorted(ports_data.values(), key=lambda x: x["port"])
            result["success"] = True
        except Exception as e:
            result["error"] = str(e)
        return result

    @staticmethod
    def scan_port(host: str, port: int, timeout: float = 0.5) -> Dict:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((host, port)) == 0
            sock.close()
            return {"port": port, "open": result, "service": NetworkService.SERVICES.get(port, "")}
        except:
            return {"port": port, "open": False}

    @staticmethod
    def scan_ports(host: str = "127.0.0.1", ports: List[int] = None) -> Dict[str, Any]:
        result = {"success": False, "host": host, "open_ports": []}
        if not ports: ports = [21,22,23,25,53,80,110,135,139,143,443,445,1433,3306,3389,5432,8080]
        try:
            with ThreadPoolExecutor(max_workers=20) as ex:
                futures = [ex.submit(NetworkService.scan_port, host, p) for p in ports]
                for f in as_completed(futures):
                    r = f.result()
                    if r["open"]: result["open_ports"].append(r)
            result["open_ports"].sort(key=lambda x: x["port"])
            result["success"] = True
        except Exception as e:
            result["error"] = str(e)
        return result

    # ============== HOSTS FILE ==============
    @staticmethod
    def get_hosts_file() -> Dict[str, Any]:
        result = {"success": False, "entries": [], "raw": ""}
        try:
            content = HOSTS_PATH.read_text(encoding='utf-8')
            result["raw"] = content
            for line in content.splitlines():
                line = line.strip()
                if line and not line.startswith('#'):
                    parts = line.split()
                    if len(parts) >= 2:
                        result["entries"].append({"ip": parts[0], "hostname": parts[1], "enabled": True})
            result["success"] = True
        except Exception as e:
            result["error"] = str(e)
        return result

    @staticmethod
    def add_host_entry(ip: str, hostname: str) -> Dict[str, Any]:
        result = {"success": False}
        try:
            content = HOSTS_PATH.read_text(encoding='utf-8')
            HOSTS_PATH.write_text(content + f"\n{ip}\t{hostname}", encoding='utf-8')
            result["success"] = True
            result["message"] = f"Adicionado: {ip} -> {hostname}"
            log_action("INFO", "network", "add_host", f"{ip} -> {hostname}")
        except PermissionError:
            result["error"] = "Sem permissão (requer Admin)"
        except Exception as e:
            result["error"] = str(e)
        return result

    @staticmethod
    def remove_host_entry(hostname: str) -> Dict[str, Any]:
        result = {"success": False}
        try:
            content = HOSTS_PATH.read_text(encoding='utf-8')
            new_lines = []
            for line in content.splitlines():
                parts = line.split()
                if len(parts) > 1 and hostname in parts[1:]:
                    continue
                new_lines.append(line)
            HOSTS_PATH.write_text('\n'.join(new_lines), encoding='utf-8')
            result["success"] = True
            result["message"] = f"Removido: {hostname}"
        except PermissionError:
            result["error"] = "Sem permissão (requer Admin)"
        except Exception as e:
            result["error"] = str(e)
        return result

    # ============== DNS BENCHMARK ==============
    DNS_SERVERS = [
        {"name": "Google", "ip": "8.8.8.8"},
        {"name": "Cloudflare", "ip": "1.1.1.1"},
        {"name": "OpenDNS", "ip": "208.67.222.222"},
        {"name": "Quad9", "ip": "9.9.9.9"},
        {"name": "AdGuard", "ip": "94.140.14.14"},
    ]

    @staticmethod
    def test_dns(dns_ip: str) -> Dict[str, Any]:
        times = []
        for _ in range(3):
            try:
                start = time.perf_counter()
                proc = subprocess.run(["nslookup", "google.com", dns_ip], capture_output=True, timeout=3)
                if proc.returncode == 0: times.append(round((time.perf_counter() - start) * 1000, 2))
            except: pass
        return {"dns": dns_ip, "avg_ms": round(sum(times)/len(times), 2) if times else 9999, "success": len(times) > 0}

    @staticmethod
    def benchmark_dns() -> Dict[str, Any]:
        result = {"success": False, "results": []}
        try:
            with ThreadPoolExecutor(max_workers=5) as ex:
                futures = {ex.submit(NetworkService.test_dns, d["ip"]): d for d in NetworkService.DNS_SERVERS}
                for f in as_completed(futures):
                    d = futures[f]
                    r = f.result()
                    if r["success"]: result["results"].append({"name": d["name"], "ip": d["ip"], "avg_ms": r["avg_ms"]})
            result["results"].sort(key=lambda x: x["avg_ms"])
            result["fastest"] = result["results"][0] if result["results"] else None
            result["success"] = True
        except Exception as e:
            result["error"] = str(e)
        return result

    @staticmethod
    def get_current_dns() -> Dict[str, Any]:
        result = {"success": False, "servers": []}
        try:
            proc = subprocess.run(["powershell", "-Command", "Get-DnsClientServerAddress -AddressFamily IPv4 | Select InterfaceAlias,ServerAddresses | ConvertTo-Json"], capture_output=True, text=True, timeout=10)
            if proc.returncode == 0:
                data = json.loads(proc.stdout) if proc.stdout.strip() else []
                if not isinstance(data, list): data = [data]
                for item in data:
                    if item.get("ServerAddresses"): result["servers"].append({"interface": item["InterfaceAlias"], "dns": item["ServerAddresses"]})
            result["success"] = True
        except Exception as e:
            result["error"] = str(e)
        return result

    # ============== WIFI ANALYZER ==============
    @staticmethod
    def get_wifi_networks() -> Dict[str, Any]:
        result = {"success": False, "networks": []}
        try:
            proc = subprocess.run(["netsh", "wlan", "show", "networks", "mode=bssid"], capture_output=True, text=True, timeout=15)
            if proc.returncode == 0:
                networks, current = [], {}
                for line in proc.stdout.splitlines():
                    line = line.strip()
                    if line.startswith("SSID") and "BSSID" not in line and ":" in line:
                        if current.get("ssid"): networks.append(current)
                        current = {"ssid": line.split(":",1)[1].strip(), "signal": 0, "channel": 0}
                    elif ("Sinal" in line or "Signal" in line) and ":" in line:
                        sig = line.split(":",1)[1].strip().replace("%","")
                        current["signal"] = int(sig) if sig.isdigit() else 0
                    elif ("Canal" in line or "Channel" in line) and ":" in line:
                        ch = line.split(":",1)[1].strip()
                        current["channel"] = int(ch) if ch.isdigit() else 0
                    elif "Autentica" in line or "Authentication" in line:
                        current["auth"] = line.split(":",1)[1].strip()
                if current.get("ssid"): networks.append(current)
                result["networks"] = sorted(networks, key=lambda x: x.get("signal",0), reverse=True)
                result["success"] = True
        except Exception as e:
            result["error"] = str(e)
        return result

    @staticmethod
    def get_wifi_info() -> Dict[str, Any]:
        result = {"success": False, "connected": False, "info": {}}
        try:
            proc = subprocess.run(["netsh", "wlan", "show", "interfaces"], capture_output=True, text=True, timeout=10)
            if proc.returncode == 0:
                for line in proc.stdout.splitlines():
                    if ":" in line:
                        k, v = line.split(":",1)
                        k, v = k.strip().lower(), v.strip()
                        if "ssid" in k and "bssid" not in k: result["info"]["ssid"] = v
                        elif "sinal" in k or "signal" in k: result["info"]["signal"] = v
                        elif "canal" in k or "channel" in k: result["info"]["channel"] = v
                        elif "estado" in k or "state" in k:
                            result["info"]["state"] = v
                            result["connected"] = "conectado" in v.lower() or "connected" in v.lower()
                result["success"] = True
        except Exception as e:
            result["error"] = str(e)
        return result

    @staticmethod
    def get_channel_usage() -> Dict[str, Any]:
        result = {"success": False, "channels": {}}
        try:
            nets = NetworkService.get_wifi_networks()
            if nets.get("success"):
                for n in nets.get("networks", []):
                    ch = n.get("channel", 0)
                    if ch:
                        if ch not in result["channels"]: result["channels"][ch] = {"count": 0, "networks": []}
                        result["channels"][ch]["count"] += 1
                        result["channels"][ch]["networks"].append(n.get("ssid"))
                result["recommended"] = min([1,6,11], key=lambda c: result["channels"].get(c, {}).get("count", 0))
                result["success"] = True
        except Exception as e:
            result["error"] = str(e)
        return result
