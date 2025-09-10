#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "claude-code-sdk",
#     "pydantic",
#     "schedule",
#     "requests",
#     "pyyaml",
#     "python-dotenv",
#     "rich",
#     "asyncio",
# ]
# ///

"""
Jarvis - Personal AI Agent System
Inspirado en la arquitectura de Agentic Drop Zone
"""

import asyncio
import json
import logging
import os
import requests
import schedule
import time
import yaml
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Optional, Dict, List

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from rich.console import Console
from rich.panel import Panel
import anthropic

# Load environment variables
load_dotenv()

console = Console()

class AgentType(str, Enum):
    """Tipos de agentes especializados para Jarvis"""
    GITHUB_TRACKER = "github_tracker"
    CALENDAR_ANALYZER = "calendar_analyzer"
    SPRINT_COACH = "sprint_coach"
    MORNING_BRIEFER = "morning_briefer"
    GOAL_TRACKER = "goal_tracker"

class TriggerType(str, Enum):
    """Tipos de triggers para ejecutar agentes"""
    SCHEDULE = "schedule"  # Basado en tiempo (cron-like)
    API_WEBHOOK = "api_webhook"  # Basado en eventos de APIs
    MANUAL = "manual"  # Ejecutado manualmente
    CONDITION = "condition"  # Basado en condiciones

class JarvisWorkflow(BaseModel):
    """Configuración de un workflow de Jarvis (similar a DropZone)"""
    name: str = Field(description="Nombre del workflow")
    agent: AgentType = Field(description="Tipo de agente a ejecutar")
    trigger: TriggerType = Field(description="Tipo de trigger")
    schedule_pattern: Optional[str] = Field(
        default=None, 
        description="Patrón de schedule (ej: '07:00', 'hourly', 'daily')"
    )
    prompt_template: str = Field(
        description="Path al template de prompt (ej: '../jarvis-data/prompts/morning_brief.md')"
    )
    model: Optional[str] = Field(default="sonnet", description="Modelo de IA a usar")
    config: Dict[str, Any] = Field(
        default_factory=dict, 
        description="Configuración específica del workflow"
    )
    enabled: bool = Field(default=True, description="Si el workflow está activo")

class JarvisConfig(BaseModel):
    """Configuración principal de Jarvis (similar a DropsConfig)"""
    workflows: List[JarvisWorkflow] = Field(description="Lista de workflows configurados")
    github_repos: List[str] = Field(default_factory=list, description="Repos a monitorear")
    sprint_goals: Dict[str, Any] = Field(default_factory=dict, description="Objetivos del sprint actual")
    personal_preferences: Dict[str, Any] = Field(default_factory=dict, description="Preferencias personales")

class DataCollectors:
    """Colectores de datos (adaptado de patrón Agents en drop zone)"""
    
    @staticmethod
    async def _save_output(workflow_name: str, content: str):
        """Guarda el output de un workflow en archivo"""
        try:
            output_dir = Path("../jarvis-data/outputs")
            if workflow_name == "morning_briefing":
                output_dir = output_dir / "briefings"
            elif "tracker" in workflow_name:
                output_dir = output_dir / "tracking_reports"
            elif "coach" in workflow_name:
                output_dir = output_dir / "coaching_sessions"
            
            output_dir.mkdir(parents=True, exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{workflow_name}_{timestamp}.md"
            filepath = output_dir / filename
            
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)
            
            console.print(f"[green]💾 Output guardado: {filepath}[/green]")
            
        except Exception as e:
            console.print(f"[yellow]⚠️ Error guardando output: {e}[/yellow]")
    
    @staticmethod
    async def load_config_data(config_file: str = "../jarvis-data/config.yaml") -> Dict[str, Any]:
        """Carga datos de configuración desde YAML"""
        try:
            with open(config_file, "r", encoding="utf-8") as f:
                return yaml.safe_load(f)
        except Exception as e:
            console.print(f"[yellow]⚠️ Error cargando config: {e}[/yellow]")
            return {}
    
    @staticmethod
    async def collect_github_activity(repos: List[str], days: int = 1) -> Dict[str, Any]:
        """Recolecta actividad de GitHub usando GitHub API"""
        github_token = os.getenv("GITHUB_TOKEN")
        if not github_token:
            console.print("[yellow]⚠️ GitHub token no encontrado, usando datos mock[/yellow]")
            return {
                "commits_today": 2,
                "prs_open": 1,
                "issues_assigned": 3,
                "repos_activity": {repo: {"commits": 1, "last_commit": "Mock commit", "branch_status": "up-to-date"} for repo in repos}
            }
        
        headers = {
            "Authorization": f"token {github_token}",
            "Accept": "application/vnd.github.v3+json"
        }
        
        github_data = {
            "commits_today": 0,
            "prs_open": 0,
            "issues_assigned": 0,
            "repos_activity": {}
        }
        
        try:
            for repo in repos:
                # Get commits from the last N days
                since = (datetime.now() - timedelta(days=days)).isoformat()
                commits_url = f"https://api.github.com/repos/{repo}/commits"
                commits_response = requests.get(commits_url, headers=headers, params={"since": since})
                
                if commits_response.status_code == 200:
                    commits = commits_response.json()
                    github_data["commits_today"] += len(commits)
                    
                    github_data["repos_activity"][repo] = {
                        "commits": len(commits),
                        "last_commit": commits[0]["commit"]["message"] if commits else None,
                        "branch_status": "up-to-date"
                    }
                else:
                    console.print(f"[yellow]⚠️ Error obteniendo commits de {repo}: {commits_response.status_code}[/yellow]")
                    github_data["repos_activity"][repo] = {"commits": 0, "last_commit": None, "branch_status": "unknown"}
                
                # Get open PRs
                prs_url = f"https://api.github.com/repos/{repo}/pulls"
                prs_response = requests.get(prs_url, headers=headers, params={"state": "open"})
                
                if prs_response.status_code == 200:
                    prs = prs_response.json()
                    github_data["prs_open"] += len(prs)
                
                # Get assigned issues
                issues_url = f"https://api.github.com/repos/{repo}/issues"
                issues_response = requests.get(issues_url, headers=headers, params={"assignee": "@me", "state": "open"})
                
                if issues_response.status_code == 200:
                    issues = issues_response.json()
                    github_data["issues_assigned"] += len(issues)
                    
        except Exception as e:
            console.print(f"[red]❌ Error recolectando datos de GitHub: {e}[/red]")
            # Fallback a datos mock en caso de error
            return {
                "commits_today": 1,
                "prs_open": 0,
                "issues_assigned": 1,
                "repos_activity": {repo: {"commits": 0, "last_commit": "Error", "branch_status": "error"} for repo in repos}
            }
        
        return github_data
    
    @staticmethod
    async def collect_calendar_events(hours_ahead: int = 24) -> Dict[str, Any]:
        """Recolecta eventos de calendario usando Google Calendar API"""
        try:
            # Intentar usar Google Calendar API real
            from google_calendar_integration import collect_google_calendar_events
            calendar_data = await collect_google_calendar_events(hours_ahead)
            return calendar_data
            
        except ImportError:
            console.print("[yellow]⚠️ Google Calendar no disponible, usando datos mock[/yellow]")
        except Exception as e:
            console.print(f"[yellow]⚠️ Error con Google Calendar ({e}), usando datos mock[/yellow]")
        
        # Fallback a datos mock
        return {
            "meetings_today": [
                {"title": "Daily Standup", "time": "09:00", "duration": 30},
                {"title": "Code Review Session", "time": "14:00", "duration": 60}
            ],
            "free_time_blocks": [
                {"start": "10:00", "end": "12:00", "duration": 120},
                {"start": "15:30", "end": "17:00", "duration": 90}
            ],
            "focus_time_available": 210,  # minutos
            "source": "mock_data"
        }
    
    @staticmethod
    async def collect_weather_info() -> Dict[str, Any]:
        """Recolecta información del clima usando OpenWeatherMap API"""
        api_key = os.getenv("OPENWEATHER_API_KEY")
        if not api_key:
            console.print("[yellow]⚠️ OpenWeather API key no encontrada, usando datos mock[/yellow]")
            return {
                "temperature": 22,
                "condition": "Parcialmente nublado",
                "recommendation": "Buen día para trabajar, considera abrir ventanas para aire fresco"
            }
        
        try:
            city = os.getenv("WEATHER_CITY", "Mexico City")
            url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric&lang=es"
            
            response = requests.get(url)
            if response.status_code == 200:
                data = response.json()
                temp = int(data["main"]["temp"])
                condition = data["weather"][0]["description"].title()
                
                # Generar recomendación basada en el clima
                if temp < 10:
                    recommendation = "Día frío, perfecto para trabajar en casa con café caliente"
                elif temp < 20:
                    recommendation = "Temperatura agradable, buen día para trabajar"
                elif temp < 30:
                    recommendation = "Buen clima, considera trabajar cerca de una ventana"
                else:
                    recommendation = "Día caluroso, mantente hidratado y usa aire acondicionado"
                
                return {
                    "temperature": temp,
                    "condition": condition,
                    "recommendation": recommendation
                }
            else:
                console.print(f"[yellow]⚠️ Error obteniendo clima: {response.status_code}[/yellow]")
                
        except Exception as e:
            console.print(f"[red]❌ Error recolectando datos del clima: {e}[/red]")
        
        # Fallback a datos mock
        return {
            "temperature": 22,
            "condition": "Información no disponible",
            "recommendation": "Revisa el clima manualmente"
        }

class JarvisAgents:
    """Agentes especializados (adaptado de Agents class)"""
    
    @staticmethod
    async def execute_workflow(workflow: JarvisWorkflow, context_data: Dict[str, Any]) -> str:
        """Ejecuta un workflow usando Claude Code (similar a prompt_claude_code)"""
        
        # Cargar template de prompt
        prompt_path = Path(workflow.prompt_template)
        if not prompt_path.exists():
            raise FileNotFoundError(f"Template no encontrado: {workflow.prompt_template}")
        
        prompt_content = prompt_path.read_text()
        
        # Preparar datos del contexto en formato más legible
        formatted_context = "\n".join([
            f"{key.replace('_', ' ').title()}: {json.dumps(value, indent=2, ensure_ascii=False) if isinstance(value, (dict, list)) else value}"
            for key, value in context_data.items()
        ])
        
        # Construir prompt completo con contexto
        full_prompt = f"""{prompt_content}

## Datos del Contexto Actual:
{formatted_context}

Por favor genera el resultado solicitado usando esta información."""
        
        # Ejecutar con Anthropic API directa
        console.print(f"[cyan]🤖 Ejecutando workflow: {workflow.name}[/cyan]")
        
        result_text = ""
        try:
            # Obtener API key
            api_key = os.getenv('ANTHROPIC_API_KEY')
            if not api_key or 'your_' in api_key:
                raise Exception("ANTHROPIC_API_KEY no configurado correctamente")
            
            # Crear cliente de Anthropic
            client = anthropic.Anthropic(api_key=api_key)
            
            # Mapear modelo
            model_mapping = {
                "sonnet": "claude-3-5-sonnet-20241022",
                "haiku": "claude-3-haiku-20240307",
                "opus": "claude-3-opus-20240229"
            }
            
            model_name = model_mapping.get(workflow.model or "sonnet", "claude-3-5-sonnet-20241022")
            
            # Hacer request
            message = client.messages.create(
                model=model_name,
                max_tokens=2000,
                messages=[
                    {"role": "user", "content": full_prompt}
                ]
            )
            
            # Obtener respuesta
            result_text = message.content[0].text if message.content else "No response"
            
            if result_text and len(result_text) > 10:
                # Mostrar en consola con estilo
                preview = result_text[:500] + "..." if len(result_text) > 500 else result_text
                console.print(
                    Panel(
                        preview,
                        title=f"[bold cyan]🧠 Jarvis • {workflow.name}[/bold cyan]",
                        border_style="cyan",
                        padding=(1, 2),
                    )
                )
            else:
                console.print(f"[yellow]⚠️ Respuesta corta: {result_text}[/yellow]")
                
        except Exception as e:
            error_msg = f"Error ejecutando workflow {workflow.name}: {e}"
            console.print(f"[red]❌ {error_msg}[/red]")
            result_text = f"ERROR: {error_msg}"
            
        # Guardar resultado si se especifica en config
        if workflow.config.get("save_output", True):
            await DataCollectors._save_output(workflow.name, result_text)
        
        return result_text
    
    @staticmethod
    async def morning_briefing(workflow: JarvisWorkflow) -> str:
        """Genera el briefing matutino"""
        # Cargar configuración para obtener repos y otros datos
        config_data = await DataCollectors.load_config_data()
        repos = []
        if "github" in config_data and "repositories" in config_data["github"]:
            repos = [f"{repo['owner']}/{repo['name']}" for repo in config_data["github"]["repositories"]]
        
        if not repos:
            repos = ["example/repo"]  # fallback
        
        context_data = {
            "user_name": config_data.get("user", {}).get("name", "Usuario"),
            "current_date": datetime.now().strftime("%Y-%m-%d"),
            "current_time": datetime.now().strftime("%H:%M"),
            "day_of_week": datetime.now().strftime("%A"),
            "timezone": config_data.get("user", {}).get("timezone", "UTC"),
            "weather_info": await DataCollectors.collect_weather_info(),
            "calendar_events": await DataCollectors.collect_calendar_events(),
            "github_yesterday": await DataCollectors.collect_github_activity(repos),
            "sprint_progress": config_data.get("sprint", {}),
            "daily_goals": config_data.get("github", {})
        }
        
        return await JarvisAgents.execute_workflow(workflow, context_data)
    
    @staticmethod
    async def github_tracking(workflow: JarvisWorkflow) -> str:
        """Trackea progreso en GitHub"""
        # Cargar configuración para obtener repos y metas
        config_data = await DataCollectors.load_config_data()
        repos = []
        if "github" in config_data and "repositories" in config_data["github"]:
            repos = [f"{repo['owner']}/{repo['name']}" for repo in config_data["github"]["repositories"]]
        
        if not repos:
            repos = ["example/repo"]
            
        context_data = {
            "user_name": config_data.get("user", {}).get("name", "Usuario"),
            "current_date": datetime.now().strftime("%Y-%m-%d"),
            "day_of_week": datetime.now().strftime("%A"),
            "monitored_repos": repos,
            "github_activity_today": await DataCollectors.collect_github_activity(repos),
            "github_goals": config_data.get("github", {}),
            "metrics_history": "Ver ../jarvis-data/data/metrics_history.json",
            "sprint_status": config_data.get("sprint", {})
        }
        
        return await JarvisAgents.execute_workflow(workflow, context_data)
    
    @staticmethod
    async def sprint_coaching(workflow: JarvisWorkflow) -> str:
        """Sprint coaching con análisis de productividad"""
        config_data = await DataCollectors.load_config_data()
        repos = []
        if "github" in config_data and "repositories" in config_data["github"]:
            repos = [f"{repo['owner']}/{repo['name']}" for repo in config_data["github"]["repositories"]]
        
        if not repos:
            repos = ["example/repo"]
        
        # Cargar datos del sprint actual
        sprint_data = {}
        try:
            sprint_file = Path("../jarvis-data/data/current_sprint.yaml")
            if sprint_file.exists():
                with open(sprint_file, 'r') as f:
                    sprint_data = yaml.safe_load(f) or {}
        except Exception as e:
            console.print(f"[yellow]⚠️ No se pudo cargar datos del sprint: {e}[/yellow]")
        
        # Generar reporte de atomic tasks
        atomic_task_report = ""
        try:
            from atomic_task_system import AtomicTaskSystem
            task_system = AtomicTaskSystem()
            atomic_task_report = task_system.generate_daily_task_report()
        except Exception as e:
            console.print(f"[yellow]⚠️ No se pudo generar reporte de atomic tasks: {e}[/yellow]")
            atomic_task_report = "Reporte de atomic tasks no disponible"
        
        context_data = {
            "user_name": config_data.get("user", {}).get("name", "Usuario"),
            "current_date": datetime.now().strftime("%Y-%m-%d"),
            "current_time": datetime.now().strftime("%H:%M"),
            "day_of_week": datetime.now().strftime("%A"),
            "github_activity_today": await DataCollectors.collect_github_activity(repos),
            "sprint_data": sprint_data,
            "atomic_tasks_report": atomic_task_report,
            "monitored_repos": repos,
            "personal_goals": config_data.get("goals", {}),
            "productivity_context": {
                "work_hours": "9:00-17:00",
                "timezone": config_data.get("user", {}).get("timezone", "UTC")
            }
        }
        
        result = await JarvisAgents.execute_workflow(workflow, context_data)
        
        # Guardar resultado del coaching
        output_dir = Path("../jarvis-data/outputs/coaching_sessions")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
        output_file = output_dir / f"coaching_{timestamp}.md"
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(f"# Sprint Coaching Session - {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n")
            f.write(result)
        
        console.print(f"[green]💾 Sprint coaching guardado: {output_file}[/green]")
        return result
    
    @staticmethod
    async def goal_analysis(workflow: JarvisWorkflow) -> str:
        """Análisis profundo de goals y progreso semanal"""
        config_data = await DataCollectors.load_config_data()
        repos = []
        if "github" in config_data and "repositories" in config_data["github"]:
            repos = [f"{repo['owner']}/{repo['name']}" for repo in config_data["github"]["repositories"]]
        
        # Cargar datos de goals personales
        goals_data = {}
        try:
            goals_file = Path("../jarvis-data/data/personal_goals.yaml")
            if goals_file.exists():
                with open(goals_file, 'r') as f:
                    goals_data = yaml.safe_load(f) or {}
        except Exception as e:
            console.print(f"[yellow]⚠️ No se pudo cargar goals personales: {e}[/yellow]")
        
        # Recolectar actividad de GitHub de los últimos 7 días
        github_weekly = []
        for i in range(7):
            date_to_check = datetime.now() - timedelta(days=i)
            # TODO: Implementar recolección histórica de datos
        
        context_data = {
            "user_name": config_data.get("user", {}).get("name", "Usuario"),
            "current_date": datetime.now().strftime("%Y-%m-%d"),
            "analysis_period": "última semana",
            "personal_goals": goals_data,
            "github_repos": repos,
            "github_weekly_activity": github_weekly,
            "productivity_trends": "Análisis de tendencias pendiente",
            "goal_categories": ["Professional", "Learning", "Productivity", "Wellness"]
        }
        
        result = await JarvisAgents.execute_workflow(workflow, context_data)
        
        # Guardar resultado del análisis
        output_dir = Path("../jarvis-data/outputs/goal_analysis")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y-%m-%d")
        output_file = output_dir / f"goal_analysis_{timestamp}.md"
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(f"# Goal Analysis - {datetime.now().strftime('%Y-%m-%d')}\n\n")
            f.write(result)
        
        console.print(f"[green]💾 Goal analysis guardado: {output_file}[/green]")
        return result

class JarvisScheduler:
    """Scheduler de workflows (adaptado de DropZoneHandler)"""
    
    def __init__(self, config: JarvisConfig):
        self.config = config
        self.running_workflows = set()
    
    def setup_schedules(self):
        """Configura todos los schedules (similar a start en AgenticDropZone)"""
        for workflow in self.config.workflows:
            if not workflow.enabled:
                continue
                
            if workflow.trigger == TriggerType.SCHEDULE and workflow.schedule_pattern:
                self._schedule_workflow(workflow)
    
    def _schedule_workflow(self, workflow: JarvisWorkflow):
        """Programa un workflow específico"""
        pattern = workflow.schedule_pattern
        
        if pattern == "daily":
            schedule.every().day.at("07:00").do(self._execute_workflow_async, workflow)
        elif pattern.startswith("hourly"):
            schedule.every().hour.do(self._execute_workflow_async, workflow)
        elif ":" in pattern:  # Formato HH:MM
            schedule.every().day.at(pattern).do(self._execute_workflow_async, workflow)
        
        console.print(f"[green]⏰ Programado: {workflow.name} - {pattern}[/green]")
    
    def _execute_workflow_async(self, workflow: JarvisWorkflow):
        """Wrapper para ejecutar workflows async"""
        if workflow.name in self.running_workflows:
            console.print(f"[yellow]⏳ Workflow {workflow.name} ya está ejecutándose[/yellow]")
            return
            
        asyncio.run(self._run_workflow(workflow))
    
    async def _run_workflow(self, workflow: JarvisWorkflow):
        """Ejecuta un workflow específico"""
        self.running_workflows.add(workflow.name)
        
        try:
            if workflow.agent == AgentType.MORNING_BRIEFER:
                result = await JarvisAgents.morning_briefing(workflow)
            elif workflow.agent == AgentType.GITHUB_TRACKER:
                result = await JarvisAgents.github_tracking(workflow)
            elif workflow.agent == AgentType.SPRINT_COACH:
                result = await JarvisAgents.sprint_coaching(workflow)
            elif workflow.agent == AgentType.GOAL_TRACKER:
                result = await JarvisAgents.goal_analysis(workflow)
            else:
                console.print(f"[red]❌ Agente no implementado: {workflow.agent}[/red]")
                return
            
            # TODO: Guardar resultado, enviar notificaciones, etc.
            
        except Exception as e:
            console.print(f"[red]❌ Error en workflow {workflow.name}: {e}[/red]")
        finally:
            self.running_workflows.remove(workflow.name)

class JarvisSystem:
    """Sistema principal de Jarvis (adaptado de AgenticDropZone)"""
    
    def __init__(self, config_file: Path = Path("../jarvis-data/config.yaml")):
        self.config_file = config_file
        self.config: Optional[JarvisConfig] = None
        self.scheduler = None
    
    def load_config(self):
        """Carga configuración desde YAML y la adapta al modelo"""
        try:
            if not self.config_file.exists():
                raise FileNotFoundError(f"Config no encontrado: {self.config_file}")
            
            with open(self.config_file, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
            
            # Convertir workflows desde el formato YAML al modelo esperado
            workflows = []
            workflows_config = data.get("workflows", {})
            
            for workflow_name, workflow_data in workflows_config.items():
                if workflow_data.get("enabled", True):
                    # Mapear nombres de workflows a tipos de agentes
                    agent_mapping = {
                        "morning_briefing": AgentType.MORNING_BRIEFER,
                        "github_tracker": AgentType.GITHUB_TRACKER,
                        "sprint_coach": AgentType.SPRINT_COACH,
                        "goal_analysis": AgentType.GOAL_TRACKER,
                        "eod_summary": AgentType.GOAL_TRACKER
                    }
                    
                    workflows.append(JarvisWorkflow(
                        name=workflow_name,
                        agent=agent_mapping.get(workflow_name, AgentType.GITHUB_TRACKER),
                        trigger=TriggerType.SCHEDULE,
                        schedule_pattern=workflow_data.get("schedule", "08:00"),
                        prompt_template=f"../jarvis-data/prompts/{workflow_name}.md",
                        model="sonnet",
                        config=workflow_data,
                        enabled=workflow_data.get("enabled", True)
                    ))
            
            # Extraer repositorios
            github_repos = []
            if "github" in data and "repositories" in data["github"]:
                github_repos = [f"{repo['owner']}/{repo['name']}" for repo in data["github"]["repositories"]]
            
            self.config = JarvisConfig(
                workflows=workflows,
                github_repos=github_repos,
                sprint_goals=data.get("sprint", {}),
                personal_preferences=data.get("user", {})
            )
            
            console.print(f"[green]✅ Configuración cargada: {len(self.config.workflows)} workflows[/green]")
            
        except Exception as e:
            console.print(f"[red]❌ Error cargando config: {e}[/red]")
            raise
    
    async def start(self):
        """Inicia el sistema Jarvis"""
        if not self.config:
            raise RuntimeError("Configuración no cargada")
        
        self.scheduler = JarvisScheduler(self.config)
        self.scheduler.setup_schedules()
        
        console.print("\n[bold cyan]🚀 Jarvis Agent System Started 🚀[/bold cyan]")
        console.print(f"[cyan]Workflows activos: {len([w for w in self.config.workflows if w.enabled])}[/cyan]")
        
        # Loop principal
        try:
            while True:
                schedule.run_pending()
                await asyncio.sleep(60)  # Check cada minuto
        except KeyboardInterrupt:
            console.print("\n[yellow]🛑 Jarvis detenido[/yellow]")

async def main():
    """Función principal"""
    console.print("\n[bold cyan]═══════════════════════════════════════[/bold cyan]")
    console.print("[bold cyan]        🧠 Jarvis AI Agent 🧠[/bold cyan]")
    console.print("[bold cyan]═══════════════════════════════════════[/bold cyan]\n")
    
    jarvis = JarvisSystem()
    jarvis.load_config()
    await jarvis.start()

if __name__ == "__main__":
    asyncio.run(main())