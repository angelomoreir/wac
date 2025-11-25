"""
AI Service - Gemini-powered intelligent assistant for QCS
"""
import json
import psutil
import platform
import requests
from datetime import datetime
from typing import Dict, Any, List, Optional
from pathlib import Path
from backend.database import get_logs, get_system_snapshots, get_cleanup_history
import shutil
import os
import glob

DATA_DIR = Path(__file__).parent.parent.parent / "database"
GEMINI_API_KEY = "AIzaSyBXJp5jYH3m_lEed19vwwvmBXxLnVHrqSs"
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"


class AIService:
    """AI-powered analysis and recommendations using Gemini"""
    
    @staticmethod
    def _call_gemini(prompt: str, max_tokens: int = 8192) -> Dict[str, Any]:
        """Call Gemini API"""
        try:
            headers = {"Content-Type": "application/json"}
            data = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "temperature": 0.7,
                    "maxOutputTokens": max_tokens
                }
            }
            
            response = requests.post(GEMINI_URL, headers=headers, json=data, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                # Handle different response structures
                candidates = result.get("candidates", [])
                if candidates:
                    content = candidates[0].get("content", {})
                    parts = content.get("parts", [])
                    if parts:
                        text = parts[0].get("text", "")
                        if text:
                            return {"success": True, "response": text}
                # If we got here, response structure was unexpected
                return {"success": False, "error": f"Resposta vazia da API. Raw: {str(result)[:200]}"}
            else:
                error_detail = response.text[:300] if response.text else "No details"
                return {"success": False, "error": f"API Error {response.status_code}: {error_detail}"}
                
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    @staticmethod
    def _get_system_context() -> str:
        """Get current system state for context"""
        try:
            cpu = psutil.cpu_percent(interval=0.5)
            mem = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            # Top processes
            procs = []
            for p in sorted(psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']), 
                          key=lambda x: x.info.get('cpu_percent', 0) or 0, reverse=True)[:5]:
                procs.append(f"{p.info['name']}: CPU {p.info['cpu_percent']}%, RAM {p.info['memory_percent']:.1f}%")
            
            context = f"""
ESTADO ATUAL DO SISTEMA:
- OS: {platform.system()} {platform.release()}
- CPU: {cpu}% utilização
- RAM: {mem.percent}% utilizada ({round(mem.available/1024**3, 1)}GB disponível de {round(mem.total/1024**3, 1)}GB)
- Disco: {disk.percent}% usado ({round(disk.free/1024**3, 1)}GB livre)
- Processos ativos: {len(psutil.pids())}

TOP 5 PROCESSOS:
{chr(10).join(procs)}
"""
            return context
        except:
            return "Erro ao obter estado do sistema"
    
    @staticmethod
    def analyze_system() -> Dict[str, Any]:
        """AI analysis of current system state"""
        result = {"success": False}
        
        try:
            context = AIService._get_system_context()
            
            # Get recent history
            snapshots = get_system_snapshots(30)
            avg_cpu = sum(s.get('cpu_percent', 0) for s in snapshots) / len(snapshots) if snapshots else 0
            avg_mem = sum(s.get('memory_percent', 0) for s in snapshots) / len(snapshots) if snapshots else 0
            
            prompt = f"""És um especialista em otimização de sistemas Windows. Analisa o seguinte estado do sistema e fornece:

{context}

HISTÓRICO RECENTE:
- CPU média: {avg_cpu:.1f}%
- RAM média: {avg_mem:.1f}%

Fornece uma análise concisa em português de Portugal com:
1. DIAGNÓSTICO: Estado geral do sistema (1-2 frases)
2. PROBLEMAS: Lista os problemas detetados (se houver)
3. RECOMENDAÇÕES: 3-5 ações específicas para melhorar performance
4. URGÊNCIA: Baixa/Média/Alta

Sê direto e prático. Máximo 300 palavras."""

            ai_result = AIService._call_gemini(prompt)
            
            if ai_result["success"]:
                result["success"] = True
                result["analysis"] = ai_result["response"]
                result["timestamp"] = datetime.now().isoformat()
                result["metrics"] = {
                    "cpu": psutil.cpu_percent(),
                    "ram": psutil.virtual_memory().percent,
                    "disk": psutil.disk_usage('/').percent
                }
            else:
                result["error"] = ai_result.get("error", "Erro na análise")
                
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def get_recommendations() -> Dict[str, Any]:
        """Get AI-powered optimization recommendations"""
        result = {"success": False, "recommendations": []}
        
        try:
            context = AIService._get_system_context()
            
            # Get cleanup history
            cleanups = get_cleanup_history(10)
            last_cleanup = cleanups[0]['timestamp'] if cleanups else "Nunca"
            
            prompt = f"""És um especialista em otimização Windows. Com base neste estado:

{context}

Última limpeza: {last_cleanup}

Gera uma lista JSON de recomendações de otimização. Cada recomendação deve ter:
- "title": título curto
- "description": descrição da ação
- "impact": "high", "medium" ou "low"
- "category": "cleanup", "performance", "security" ou "startup"
- "action": identificador da ação (ex: "clear_temp", "disable_service", "kill_process")

Responde APENAS com o JSON array, sem markdown ou texto adicional. Máximo 5 recomendações."""

            ai_result = AIService._call_gemini(prompt, 2048)
            
            if ai_result["success"]:
                try:
                    # Parse JSON from response
                    text = ai_result["response"].strip()
                    if text.startswith("```"):
                        text = text.split("```")[1]
                        if text.startswith("json"):
                            text = text[4:]
                    recommendations = json.loads(text)
                    result["recommendations"] = recommendations
                    result["success"] = True
                except:
                    result["recommendations"] = [{"title": "Análise disponível", "description": ai_result["response"], "impact": "medium", "category": "info"}]
                    result["success"] = True
            else:
                result["error"] = ai_result.get("error")
                
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def chat(message: str, history: List[Dict] = None) -> Dict[str, Any]:
        """Chat with AI assistant about system"""
        result = {"success": False}
        
        try:
            context = AIService._get_system_context()
            
            # Build conversation history
            conv_history = ""
            if history:
                for h in history[-5:]:  # Last 5 messages
                    conv_history += f"Utilizador: {h.get('user', '')}\nAssistente: {h.get('assistant', '')}\n\n"
            
            prompt = f"""És o QCS Assistant, um assistente inteligente para otimização de PCs Windows. 
Respondes sempre em português de Portugal, de forma concisa e útil.

CONTEXTO DO SISTEMA:
{context}

{f"HISTÓRICO DA CONVERSA:{chr(10)}{conv_history}" if conv_history else ""}

PERGUNTA DO UTILIZADOR: {message}

Responde de forma útil e prática. Se o utilizador pedir uma ação específica (limpar, otimizar, etc.), 
explica o que pode ser feito através da aplicação QCS. Máximo 200 palavras."""

            ai_result = AIService._call_gemini(prompt, 1500)
            
            if ai_result["success"]:
                result["success"] = True
                result["response"] = ai_result["response"]
            else:
                result["error"] = ai_result.get("error")
                
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def diagnose_problem(problem: str) -> Dict[str, Any]:
        """AI diagnosis of a specific problem"""
        result = {"success": False}
        
        try:
            context = AIService._get_system_context()
            
            # Get recent logs
            logs = get_logs(20)
            log_summary = "\n".join([f"[{l['level']}] {l['category']}: {l['action']}" for l in logs[:10]])
            
            prompt = f"""És um técnico especialista em Windows. O utilizador reportou este problema:

PROBLEMA: {problem}

{context}

LOGS RECENTES:
{log_summary}

Fornece um diagnóstico em português de Portugal com:
1. CAUSA PROVÁVEL: O que está a causar o problema
2. SOLUÇÃO: Passos para resolver (numerados)
3. PREVENÇÃO: Como evitar no futuro

Sê específico e prático. Máximo 250 palavras."""

            ai_result = AIService._call_gemini(prompt, 1500)
            
            if ai_result["success"]:
                result["success"] = True
                result["diagnosis"] = ai_result["response"]
            else:
                result["error"] = ai_result.get("error")
                
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def predict_issues() -> Dict[str, Any]:
        """Predict potential future issues based on trends"""
        result = {"success": False, "predictions": []}
        
        try:
            # Get historical data
            snapshots = get_system_snapshots(60)
            
            if len(snapshots) < 10:
                result["error"] = "Dados insuficientes para previsão (mínimo 10 snapshots)"
                return result
            
            # Calculate trends
            recent = snapshots[:10]
            older = snapshots[-10:]
            
            cpu_trend = sum(s['cpu_percent'] for s in recent)/10 - sum(s['cpu_percent'] for s in older)/10
            mem_trend = sum(s['memory_percent'] for s in recent)/10 - sum(s['memory_percent'] for s in older)/10
            disk_trend = sum(s['disk_percent'] for s in recent)/10 - sum(s['disk_percent'] for s in older)/10
            
            prompt = f"""És um analista de sistemas. Com base nestes dados de tendência:

TENDÊNCIAS (diferença recente vs anterior):
- CPU: {cpu_trend:+.1f}% (atual: {recent[0]['cpu_percent']}%)
- RAM: {mem_trend:+.1f}% (atual: {recent[0]['memory_percent']}%)
- Disco: {disk_trend:+.1f}% (atual: {recent[0]['disk_percent']}%)

Valores positivos = a aumentar, negativos = a diminuir

Gera previsões de problemas em formato JSON:
[{{"issue": "descrição", "probability": "high/medium/low", "timeframe": "tempo estimado", "prevention": "como prevenir"}}]

Responde APENAS com JSON, sem texto adicional. Máximo 3 previsões relevantes."""

            ai_result = AIService._call_gemini(prompt, 1500)
            
            if ai_result["success"]:
                try:
                    text = ai_result["response"].strip()
                    if text.startswith("```"):
                        text = text.split("```")[1]
                        if text.startswith("json"):
                            text = text[4:]
                    result["predictions"] = json.loads(text)
                    result["success"] = True
                except:
                    result["predictions"] = [{"issue": ai_result["response"], "probability": "medium", "timeframe": "N/A"}]
                    result["success"] = True
                    
                result["trends"] = {"cpu": cpu_trend, "ram": mem_trend, "disk": disk_trend}
            else:
                result["error"] = ai_result.get("error")
                
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def explain_process(process_name: str) -> Dict[str, Any]:
        """Explain what a process does and if it's safe"""
        result = {"success": False}
        
        try:
            prompt = f"""És um especialista em processos Windows. Explica o processo "{process_name}":

1. O QUE É: Descrição breve do processo
2. ORIGEM: Programa/serviço a que pertence
3. NECESSÁRIO: Sim/Não/Depende - se é essencial ao sistema
4. SEGURO: Se é seguro terminar o processo
5. RECOMENDAÇÃO: O que fazer com este processo

Responde em português de Portugal, de forma concisa. Máximo 150 palavras."""

            ai_result = AIService._call_gemini(prompt, 1500)
            
            if ai_result["success"]:
                result["success"] = True
                result["explanation"] = ai_result["response"]
                result["process"] = process_name
            else:
                result["error"] = ai_result.get("error")
                
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def generate_optimization_plan() -> Dict[str, Any]:
        """Generate a complete optimization plan"""
        result = {"success": False}
        
        try:
            context = AIService._get_system_context()
            
            # Get various system info
            startup_count = len(list(psutil.win_service_iter())) if hasattr(psutil, 'win_service_iter') else 0
            
            prompt = f"""És um consultor de otimização de PCs. Cria um plano completo de otimização:

{context}

Cria um plano estruturado em JSON com:
{{
  "summary": "resumo do estado",
  "score": 1-100 (saúde do sistema),
  "immediate_actions": ["ações urgentes"],
  "weekly_maintenance": ["tarefas semanais"],
  "monthly_maintenance": ["tarefas mensais"],
  "estimated_improvement": "melhoria esperada em %"
}}

Responde APENAS com JSON válido."""

            ai_result = AIService._call_gemini(prompt, 2048)
            
            if ai_result["success"]:
                try:
                    text = ai_result["response"].strip()
                    if text.startswith("```"):
                        text = text.split("```")[1]
                        if text.startswith("json"):
                            text = text[4:]
                    result["plan"] = json.loads(text)
                    result["success"] = True
                except:
                    result["plan"] = {"summary": ai_result["response"]}
                    result["success"] = True
            else:
                result["error"] = ai_result.get("error")
                
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    # ============== COMANDOS NATURAIS ==============
    
    @staticmethod
    def execute_natural_command(command: str) -> Dict[str, Any]:
        """Parse natural language command and execute action"""
        result = {"success": False, "action": None, "executed": False}
        
        try:
            prompt = f"""És um parser de comandos. O utilizador disse: "{command}"

Analisa e responde APENAS com JSON:
{{"action": "nome_acao", "params": {{"param1": "valor"}}, "message": "resposta amigável"}}

Ações disponíveis:
- clear_temp: Limpar temporários
- flush_dns: Limpar DNS
- kill_process: Terminar processo (params: process_name)
- optimize_memory: Otimizar RAM
- list_processes: Listar processos
- system_info: Info do sistema
- empty_recycle_bin: Esvaziar reciclagem
- none: Não reconhecido

Responde APENAS JSON."""

            ai_result = AIService._call_gemini(prompt, 500)
            
            if not ai_result["success"]:
                result["error"] = ai_result.get("error")
                return result
            
            try:
                text = ai_result["response"].strip()
                if "```" in text:
                    text = text.split("```")[1].replace("json", "").strip()
                parsed = json.loads(text)
            except:
                result["response"] = "Não entendi. Tenta: 'limpa temporários', 'mostra processos', 'otimiza RAM'"
                result["success"] = True
                return result
            
            action = parsed.get("action", "none")
            params = parsed.get("params", {})
            
            if action == "none":
                result["response"] = parsed.get("message", "Comando não reconhecido.")
                result["success"] = True
                return result
            
            result["action"] = action
            exec_result = AIService._execute_action(action, params)
            result["executed"] = exec_result.get("success", False)
            result["response"] = exec_result.get("message", "Executado.")
            result["success"] = True
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def _execute_action(action: str, params: dict) -> Dict[str, Any]:
        """Execute a specific action"""
        import subprocess
        import ctypes
        result = {"success": False}
        
        try:
            if action == "clear_temp":
                count = 0
                for temp_path in [os.environ.get('TEMP', ''), r'C:\Windows\Temp']:
                    if temp_path and os.path.exists(temp_path):
                        for item in os.listdir(temp_path):
                            try:
                                fp = os.path.join(temp_path, item)
                                if os.path.isfile(fp):
                                    os.remove(fp)
                                else:
                                    shutil.rmtree(fp, ignore_errors=True)
                                count += 1
                            except: pass
                result = {"success": True, "message": f"✓ {count} ficheiros temporários removidos!"}
                
            elif action == "flush_dns":
                subprocess.run(["ipconfig", "/flushdns"], capture_output=True)
                result = {"success": True, "message": "✓ Cache DNS limpo!"}
                
            elif action == "kill_process":
                pname = params.get("process_name", "")
                killed = 0
                for p in psutil.process_iter(['name', 'pid']):
                    if pname.lower() in p.info['name'].lower():
                        try:
                            psutil.Process(p.info['pid']).terminate()
                            killed += 1
                        except: pass
                result = {"success": killed > 0, "message": f"✓ {killed} processos '{pname}' terminados" if killed else f"Processo '{pname}' não encontrado"}
                
            elif action == "optimize_memory":
                cleared = 0
                for p in psutil.process_iter(['pid']):
                    try:
                        h = ctypes.windll.kernel32.OpenProcess(0x1F0FFF, False, p.info['pid'])
                        if h:
                            ctypes.windll.psapi.EmptyWorkingSet(h)
                            ctypes.windll.kernel32.CloseHandle(h)
                            cleared += 1
                    except: pass
                result = {"success": True, "message": f"✓ RAM otimizada! ({cleared} processos)"}
                
            elif action == "list_processes":
                procs = sorted(psutil.process_iter(['name', 'cpu_percent', 'memory_percent']),
                             key=lambda x: x.info.get('cpu_percent', 0) or 0, reverse=True)[:8]
                lines = [f"• {p.info['name']}: CPU {p.info['cpu_percent']}%" for p in procs]
                result = {"success": True, "message": "Top processos:\n" + "\n".join(lines)}
                
            elif action == "system_info":
                cpu, mem, disk = psutil.cpu_percent(), psutil.virtual_memory(), psutil.disk_usage('/')
                result = {"success": True, "message": f"CPU: {cpu}% | RAM: {mem.percent}% | Disco: {disk.percent}%"}
                
            elif action == "empty_recycle_bin":
                subprocess.run(["PowerShell", "-Command", "Clear-RecycleBin -Force -ErrorAction SilentlyContinue"], capture_output=True)
                result = {"success": True, "message": "✓ Reciclagem esvaziada!"}
            else:
                result = {"success": False, "message": f"Ação '{action}' não disponível"}
                
        except Exception as e:
            result = {"success": False, "message": f"Erro: {e}"}
        
        return result
    
    # ============== DASHBOARD INTELIGENTE ==============
    
    @staticmethod
    def get_smart_dashboard() -> Dict[str, Any]:
        """Generate AI-powered dashboard summary"""
        result = {"success": False}
        
        try:
            cpu = psutil.cpu_percent(interval=0.5)
            mem = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            top_procs = sorted(psutil.process_iter(['name', 'cpu_percent', 'memory_percent']),
                             key=lambda x: (x.info.get('cpu_percent', 0) or 0), reverse=True)[:5]
            
            health = 100 - (20 if cpu > 80 else 10 if cpu > 50 else 0) - (25 if mem.percent > 85 else 10 if mem.percent > 70 else 0) - (25 if disk.percent > 90 else 10 if disk.percent > 80 else 0)
            status = "critical" if health < 50 else "warning" if health < 75 else "good"
            
            prompt = f"""PC: CPU {cpu}%, RAM {mem.percent}%, Disco {disk.percent}%, Saúde {health}/100
Dá um resumo de 1 frase e 1 dica curta. JSON: {{"summary": "...", "tip": "..."}}"""

            ai_result = AIService._call_gemini(prompt, 300)
            
            ai_data = {"summary": "Sistema operacional", "tip": "Mantém o sistema limpo"}
            if ai_result["success"]:
                try:
                    text = ai_result["response"].strip()
                    if "```" in text: text = text.split("```")[1].replace("json", "").strip()
                    ai_data = json.loads(text)
                except: pass
            
            result.update({
                "success": True, "health_score": health, "status": status,
                "summary": ai_data.get("summary", ""), "tip": ai_data.get("tip", ""),
                "metrics": {"cpu": cpu, "ram": mem.percent, "ram_free_gb": round(mem.available/1024**3, 1), "disk": disk.percent},
                "top_processes": [{"name": p.info['name'], "cpu": p.info['cpu_percent']} for p in top_procs]
            })
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    # ============== LIMPEZA INTELIGENTE ==============
    
    @staticmethod
    def smart_cleanup_scan() -> Dict[str, Any]:
        """Scan for cleanable items with AI recommendations"""
        result = {"success": False, "items": [], "total_size_mb": 0}
        
        try:
            items = []
            scan_paths = [
                (os.environ.get('TEMP', ''), "Temporários do Utilizador", "temp"),
                (r'C:\Windows\Temp', "Temporários do Windows", "temp"),
                (os.path.expandvars(r'%LOCALAPPDATA%\Google\Chrome\User Data\Default\Cache'), "Cache Chrome", "browser"),
                (os.path.expandvars(r'%LOCALAPPDATA%\Microsoft\Edge\User Data\Default\Cache'), "Cache Edge", "browser"),
                (r'C:\Windows\Prefetch', "Windows Prefetch", "system"),
            ]
            
            for path, name, cat in scan_paths:
                if path and os.path.exists(path):
                    size = sum(os.path.getsize(os.path.join(dp, f)) for dp, dn, fn in os.walk(path) for f in fn if os.path.exists(os.path.join(dp, f)))
                    if size > 1024 * 1024:  # > 1MB
                        items.append({"id": cat + "_" + str(hash(path))[-6:], "name": name, "path": path, "size_mb": round(size/1024/1024, 2), "category": cat, "safe": True})
            
            total = sum(i["size_mb"] for i in items)
            
            result.update({"success": True, "items": items, "total_size_mb": round(total, 2),
                          "ai_recommendation": f"Podes libertar ~{round(total)}MB de espaço com segurança." if total > 10 else "Sistema relativamente limpo."})
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    @staticmethod
    def smart_cleanup_execute(item_ids: List[str]) -> Dict[str, Any]:
        """Execute cleanup for selected items"""
        result = {"success": False, "cleaned": [], "freed_mb": 0}
        
        try:
            scan = AIService.smart_cleanup_scan()
            items_map = {i["id"]: i for i in scan.get("items", [])}
            
            for iid in item_ids:
                item = items_map.get(iid)
                if item and os.path.exists(item["path"]):
                    try:
                        for f in os.listdir(item["path"]):
                            try:
                                fp = os.path.join(item["path"], f)
                                if os.path.isfile(fp): os.remove(fp)
                                else: shutil.rmtree(fp, ignore_errors=True)
                            except: pass
                        result["cleaned"].append(item["name"])
                        result["freed_mb"] += item["size_mb"]
                    except: pass
            
            result.update({"success": True, "freed_mb": round(result["freed_mb"], 2),
                          "message": f"✓ {result['freed_mb']}MB libertados!"})
        except Exception as e:
            result["error"] = str(e)
        
        return result
