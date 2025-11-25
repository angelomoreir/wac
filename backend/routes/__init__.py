# API Routes package
from backend.routes.system_routes import router as system_router
from backend.routes.cleaner_routes import router as cleaner_router
from backend.routes.startup_routes import router as startup_router
from backend.routes.services_routes import router as services_router
from backend.routes.registry_routes import router as registry_router
from backend.routes.quickfix_routes import router as quickfix_router
from backend.routes.scheduler_routes import router as scheduler_router
from backend.routes.hardware_routes import router as hardware_router
from backend.routes.advanced_cleaner_routes import router as advanced_cleaner_router
from backend.routes.optimization_routes import router as optimization_router
from backend.routes.security_routes import router as security_router
from backend.routes.monitoring_routes import router as monitoring_router
from backend.routes.automation_routes import router as automation_router
from backend.routes.performance_routes import router as performance_router
from backend.routes.network_routes import router as network_router
from backend.routes.reports_routes import router as reports_router
from backend.routes.ai_routes import router as ai_router
from backend.routes.utilities_routes import router as utilities_router

__all__ = [
    "system_router",
    "cleaner_router",
    "startup_router",
    "services_router",
    "registry_router",
    "quickfix_router",
    "scheduler_router",
    "hardware_router",
    "advanced_cleaner_router",
    "optimization_router",
    "security_router",
    "monitoring_router",
    "automation_router",
    "performance_router",
    "network_router",
    "reports_router",
    "ai_router",
    "utilities_router"
]
