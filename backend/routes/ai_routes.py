"""
AI API routes - Gemini-powered intelligent assistant
"""
from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional
from backend.services.ai_service import AIService

router = APIRouter(prefix="/api/ai", tags=["ai"])


class ChatMessage(BaseModel):
    message: str
    history: Optional[List[dict]] = None


class DiagnoseRequest(BaseModel):
    problem: str


class ProcessRequest(BaseModel):
    process_name: str


class CommandRequest(BaseModel):
    command: str


class CleanupRequest(BaseModel):
    item_ids: List[str]


@router.get("/analyze")
async def analyze_system():
    """Get AI analysis of current system state"""
    return AIService.analyze_system()


@router.get("/recommendations")
async def get_recommendations():
    """Get AI-powered optimization recommendations"""
    return AIService.get_recommendations()


@router.post("/chat")
async def chat(request: ChatMessage):
    """Chat with AI assistant"""
    return AIService.chat(request.message, request.history)


@router.post("/diagnose")
async def diagnose_problem(request: DiagnoseRequest):
    """AI diagnosis of a specific problem"""
    return AIService.diagnose_problem(request.problem)


@router.get("/predict")
async def predict_issues():
    """Predict potential future issues"""
    return AIService.predict_issues()


@router.post("/explain-process")
async def explain_process(request: ProcessRequest):
    """Explain what a process does"""
    return AIService.explain_process(request.process_name)


@router.get("/optimization-plan")
async def get_optimization_plan():
    """Generate complete optimization plan"""
    return AIService.generate_optimization_plan()


# ============== NOVOS ENDPOINTS ==============

@router.post("/command")
async def execute_command(request: CommandRequest):
    """Execute natural language command"""
    return AIService.execute_natural_command(request.command)


@router.get("/dashboard")
async def get_smart_dashboard():
    """Get AI-powered dashboard summary"""
    return AIService.get_smart_dashboard()


@router.get("/smart-cleanup/scan")
async def smart_cleanup_scan():
    """Scan for cleanable items"""
    return AIService.smart_cleanup_scan()


@router.post("/smart-cleanup/execute")
async def smart_cleanup_execute(request: CleanupRequest):
    """Execute smart cleanup"""
    return AIService.smart_cleanup_execute(request.item_ids)
