"""
QCS - QuantumCare Suite - Main FastAPI Application
"""
import asyncio
import json
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from typing import List

from backend.config import settings, STATIC_DIR, TEMPLATES_DIR
from backend.database import init_database
from backend.routes import (
    system_router, cleaner_router, startup_router,
    services_router, registry_router, quickfix_router, scheduler_router,
    hardware_router, advanced_cleaner_router, optimization_router, security_router,
    monitoring_router, automation_router, performance_router, network_router,
    reports_router, ai_router, utilities_router
)
from backend.services.system_service import SystemService


# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
    
    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
    
    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass


manager = ConnectionManager()


# Background task for real-time monitoring
async def monitor_system():
    """Background task to send system stats via WebSocket"""
    while True:
        try:
            if manager.active_connections:
                cpu = SystemService.get_cpu_info()
                memory = SystemService.get_memory_info()
                
                await manager.broadcast({
                    "type": "system_stats",
                    "data": {
                        "cpu_percent": cpu["usage_percent"],
                        "memory_percent": memory["percent"],
                        "memory_used_gb": memory["used_gb"],
                        "memory_total_gb": memory["total_gb"],
                    }
                })
        except Exception as e:
            print(f"Monitor error: {e}")
        
        await asyncio.sleep(2)  # Update every 2 seconds


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    init_database()
    # Start background monitoring task
    task = asyncio.create_task(monitor_system())
    yield
    # Shutdown
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Windows optimization and maintenance application",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Templates
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# Include API routers
app.include_router(system_router)
app.include_router(cleaner_router)
app.include_router(startup_router)
app.include_router(services_router)
app.include_router(registry_router)
app.include_router(quickfix_router)
app.include_router(scheduler_router)
app.include_router(hardware_router)
app.include_router(advanced_cleaner_router)
app.include_router(optimization_router)
app.include_router(security_router)
app.include_router(monitoring_router)
app.include_router(automation_router)
app.include_router(performance_router)
app.include_router(network_router)
app.include_router(reports_router)
app.include_router(ai_router)
app.include_router(utilities_router)


# WebSocket endpoint for real-time updates
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive and handle incoming messages
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # Handle different message types
            if message.get("type") == "get_stats":
                cpu = SystemService.get_cpu_info()
                memory = SystemService.get_memory_info()
                disks = SystemService.get_disk_info()
                
                await websocket.send_json({
                    "type": "full_stats",
                    "data": {
                        "cpu": cpu,
                        "memory": memory,
                        "disks": disks
                    }
                })
            elif message.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        print(f"WebSocket error: {e}")
        manager.disconnect(websocket)


# Page routes
@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Main dashboard page"""
    return templates.TemplateResponse("dashboard.html", {"request": request})


@app.get("/cleaner", response_class=HTMLResponse)
async def cleaner_page(request: Request):
    """System cleaner page"""
    return templates.TemplateResponse("cleaner.html", {"request": request})


@app.get("/startup", response_class=HTMLResponse)
async def startup_page(request: Request):
    """Startup manager page"""
    return templates.TemplateResponse("startup.html", {"request": request})


@app.get("/services", response_class=HTMLResponse)
async def services_page(request: Request):
    """Services manager page"""
    return templates.TemplateResponse("services.html", {"request": request})


@app.get("/registry", response_class=HTMLResponse)
async def registry_page(request: Request):
    """Registry tools page"""
    return templates.TemplateResponse("registry.html", {"request": request})


@app.get("/quickfix", response_class=HTMLResponse)
async def quickfix_page(request: Request):
    """Quick fix page"""
    return templates.TemplateResponse("quickfix.html", {"request": request})


@app.get("/scheduler", response_class=HTMLResponse)
async def scheduler_page(request: Request):
    """Task scheduler page"""
    return templates.TemplateResponse("scheduler.html", {"request": request})


@app.get("/logs", response_class=HTMLResponse)
async def logs_page(request: Request):
    """Logs page"""
    return templates.TemplateResponse("logs.html", {"request": request})


@app.get("/hardware", response_class=HTMLResponse)
async def hardware_page(request: Request):
    """Hardware info page"""
    return templates.TemplateResponse("hardware.html", {"request": request})


@app.get("/advanced-cleaner", response_class=HTMLResponse)
async def advanced_cleaner_page(request: Request):
    """Advanced cleaner page"""
    return templates.TemplateResponse("advanced_cleaner.html", {"request": request})


@app.get("/optimization", response_class=HTMLResponse)
async def optimization_page(request: Request):
    """Optimization page"""
    return templates.TemplateResponse("optimization.html", {"request": request})


@app.get("/security", response_class=HTMLResponse)
async def security_page(request: Request):
    """Security page"""
    return templates.TemplateResponse("security.html", {"request": request})


@app.get("/monitoring", response_class=HTMLResponse)
async def monitoring_page(request: Request):
    """Monitoring page"""
    return templates.TemplateResponse("monitoring.html", {"request": request})


@app.get("/automation", response_class=HTMLResponse)
async def automation_page(request: Request):
    """Automation page"""
    return templates.TemplateResponse("automation.html", {"request": request})


@app.get("/performance", response_class=HTMLResponse)
async def performance_page(request: Request):
    """Advanced Performance page"""
    return templates.TemplateResponse("performance.html", {"request": request})


@app.get("/network", response_class=HTMLResponse)
async def network_page(request: Request):
    """Network Tools page"""
    return templates.TemplateResponse("network.html", {"request": request})


@app.get("/reports", response_class=HTMLResponse)
async def reports_page(request: Request):
    """Reports & Analysis page"""
    return templates.TemplateResponse("reports.html", {"request": request})


@app.get("/ai", response_class=HTMLResponse)
async def ai_page(request: Request):
    """AI Assistant page"""
    return templates.TemplateResponse("ai.html", {"request": request})


@app.get("/utilities", response_class=HTMLResponse)
async def utilities_page(request: Request):
    """Utilities page - File converters"""
    return templates.TemplateResponse("utilities.html", {"request": request})


# Health check endpoint
@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "version": settings.APP_VERSION}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
