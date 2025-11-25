"""
Network API routes - Monitor, Port Scanner, Hosts Editor, DNS Benchmark, WiFi Analyzer
"""
from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional
from backend.services.network_service import NetworkService

router = APIRouter(prefix="/api/network", tags=["network"])


class HostEntry(BaseModel):
    ip: str
    hostname: str


class ScanRequest(BaseModel):
    host: str = "127.0.0.1"
    ports: Optional[List[int]] = None


# Network Monitor
@router.get("/stats")
async def get_network_stats():
    return NetworkService.get_network_stats()


@router.get("/speed")
async def get_network_speed():
    return NetworkService.get_network_speed()


@router.get("/connections")
async def get_connections():
    return NetworkService.get_connections_by_process()


# Port Scanner
@router.get("/ports")
async def get_open_ports():
    return NetworkService.get_open_ports()


@router.post("/ports/scan")
async def scan_ports(request: ScanRequest):
    return NetworkService.scan_ports(request.host, request.ports)


# Hosts File
@router.get("/hosts")
async def get_hosts():
    return NetworkService.get_hosts_file()


@router.post("/hosts")
async def add_host(entry: HostEntry):
    return NetworkService.add_host_entry(entry.ip, entry.hostname)


@router.delete("/hosts/{hostname}")
async def remove_host(hostname: str):
    return NetworkService.remove_host_entry(hostname)


# DNS Benchmark
@router.get("/dns/current")
async def get_current_dns():
    return NetworkService.get_current_dns()


@router.get("/dns/benchmark")
async def benchmark_dns():
    return NetworkService.benchmark_dns()


# WiFi Analyzer
@router.get("/wifi/networks")
async def get_wifi_networks():
    return NetworkService.get_wifi_networks()


@router.get("/wifi/info")
async def get_wifi_info():
    return NetworkService.get_wifi_info()


@router.get("/wifi/channels")
async def get_channel_usage():
    return NetworkService.get_channel_usage()
