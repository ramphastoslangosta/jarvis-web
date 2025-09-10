#!/usr/bin/env python3
"""
Jarvis Web Interface - FastAPI Application
Main entry point for the web-based Jarvis control panel
"""

from fastapi import FastAPI, Request, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import asyncio
import json
import sys
import os
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any
import uvicorn

# Import modules from current directory
# sys.path.append(str(Path(__file__).parent.parent))

from atomic_task_system import AtomicTaskSystem, TaskStatus, TaskPriority, TaskType
from jarvis_system import JarvisSystem, JarvisScheduler
import yaml

# Initialize FastAPI app
app = FastAPI(
    title="Jarvis AI Agent Control Panel",
    description="Web interface for managing and monitoring the Jarvis AI personal assistant system",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup templates and static files
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

# Global system instances
task_system = AtomicTaskSystem(Path("../jarvis-data/data"))
jarvis_system = JarvisSystem(Path("../jarvis-data/config.yaml"))
jarvis_system.load_config()

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except:
                # Connection was closed, remove it
                self.active_connections.remove(connection)

manager = ConnectionManager()

# Utility functions
def load_config_data():
    """Load Jarvis configuration"""
    try:
        config_file = Path("../jarvis-data/config.yaml")
        if config_file.exists():
            with open(config_file, 'r') as f:
                return yaml.safe_load(f)
    except Exception as e:
        print(f"Error loading config: {e}")
    return {}

def load_sprint_data():
    """Load current sprint data"""
    try:
        sprint_file = Path("../jarvis-data/data/current_sprint.yaml")
        if sprint_file.exists():
            with open(sprint_file, 'r') as f:
                return yaml.safe_load(f)
    except Exception as e:
        print(f"Error loading sprint data: {e}")
    return {}

def get_system_status():
    """Get overall system status"""
    config = load_config_data()
    sprint = load_sprint_data()
    task_stats = task_system.get_task_statistics()
    
    # Count workflows
    workflows = config.get('workflows', {})
    active_workflows = len([w for w in workflows.values() if w.get('enabled', True)])
    
    return {
        "status": "healthy",
        "workflows": {
            "total": len(workflows),
            "active": active_workflows,
            "last_run": "2025-09-10 11:19:05"  # Would be dynamic in real implementation
        },
        "tasks": {
            "total": task_stats.get('total', 0),
            "in_progress": task_stats.get('by_status', {}).get('in_progress', 0),
            "completed_today": 0  # Would calculate from today's data
        },
        "sprint": {
            "name": sprint.get('sprint_info', {}).get('name', 'No Sprint'),
            "progress": 60,  # Would calculate from objectives
            "days_remaining": 12
        }
    }

# Routes

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Main dashboard page"""
    system_status = get_system_status()
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "page_title": "Dashboard",
        "system_status": system_status
    })

@app.get("/tasks", response_class=HTMLResponse)
async def tasks_page(request: Request):
    """Tasks management page"""
    return templates.TemplateResponse("tasks.html", {
        "request": request,
        "page_title": "Tasks"
    })

@app.get("/workflows", response_class=HTMLResponse)
async def workflows_page(request: Request):
    """Workflows control page"""
    config = load_config_data()
    workflows = config.get('workflows', {})
    return templates.TemplateResponse("workflows.html", {
        "request": request,
        "page_title": "Workflows",
        "workflows": workflows
    })

@app.get("/reports", response_class=HTMLResponse)
async def reports_page(request: Request):
    """Reports and analytics page"""
    return templates.TemplateResponse("reports.html", {
        "request": request,
        "page_title": "Reports"
    })

@app.get("/settings", response_class=HTMLResponse)
async def settings_page(request: Request):
    """Settings and configuration page"""
    config = load_config_data()
    return templates.TemplateResponse("settings.html", {
        "request": request,
        "page_title": "Settings",
        "config": config
    })

@app.get("/debug", response_class=HTMLResponse)
async def debug_page():
    """Debug page for testing tasks"""
    with open("debug_tasks.html", 'r') as f:
        return HTMLResponse(content=f.read())

@app.get("/test", response_class=HTMLResponse)
async def test_page():
    """Simple test page for task containers"""
    with open("test_tasks.html", 'r') as f:
        return HTMLResponse(content=f.read())

# API Routes

@app.get("/api/status")
async def api_status():
    """Get system status"""
    return get_system_status()

@app.get("/api/dashboard")
async def api_dashboard():
    """Get dashboard data with real metrics"""
    from metrics_system import get_dashboard_metrics
    
    try:
        # Get comprehensive dashboard data from metrics system
        dashboard_data = await get_dashboard_metrics()
        return dashboard_data
    except Exception as e:
        # Fallback to basic system status if metrics system fails
        print(f"Error getting dashboard metrics: {e}")
        system_status = get_system_status()
        sprint_data = load_sprint_data()
        
        return {
            "system_status": system_status,
            "sprint_info": sprint_data.get('sprint_info', {}),
            "today_metrics": sprint_data.get('daily_metrics', {}).get(datetime.now().strftime('%Y-%m-%d'), {}),
            "error": "Metrics system unavailable, showing basic data"
        }

@app.get("/api/tasks")
async def api_get_tasks(status: str = None, priority: str = None):
    """Get tasks with optional filtering"""
    tasks = list(task_system.tasks.values())
    
    # Apply filters
    if status:
        tasks = [t for t in tasks if t.status.value == status]
    if priority:
        tasks = [t for t in tasks if t.priority.value == priority]
    
    return {
        "tasks": [
            {
                "id": task.id,
                "title": task.title,
                "description": task.description,
                "status": task.status.value,
                "priority": task.priority.value,
                "type": task.type.value,
                "estimated_hours": task.estimated_hours,
                "actual_hours": task.actual_hours,
                "created_at": task.created_at,
                "started_at": task.started_at,
                "completed_at": task.completed_at,
                "parent_objective": task.parent_objective_id,
                "tags": task.tags,
                "acceptance_criteria": task.acceptance_criteria
            } for task in tasks
        ],
        "total": len(tasks)
    }

@app.put("/api/tasks/{task_id}")
async def api_update_task(task_id: str, update_data: dict):
    """Update a task"""
    try:
        # Find task by ID prefix
        full_task_id = None
        for tid in task_system.tasks.keys():
            if tid.startswith(task_id):
                full_task_id = tid
                break
        
        if not full_task_id:
            raise HTTPException(status_code=404, detail="Task not found")
        
        task = task_system.tasks[full_task_id]
        
        # Update status if provided
        if 'status' in update_data:
            new_status = TaskStatus(update_data['status'])
            task_system.update_task_status(full_task_id, new_status)
            
            # Broadcast update via WebSocket
            await manager.broadcast(json.dumps({
                "type": "task_updated",
                "task_id": full_task_id,
                "status": new_status.value,
                "timestamp": datetime.now().isoformat()
            }))
        
        return {"success": True, "message": "Task updated successfully"}
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/workflows/{workflow_name}/run")
async def api_run_workflow(workflow_name: str):
    """Run a workflow manually"""
    try:
        # Find the workflow
        workflow = None
        for w in jarvis_system.config.workflows:
            if w.name == workflow_name:
                workflow = w
                break
        
        if not workflow:
            raise HTTPException(status_code=404, detail="Workflow not found")
        
        # Broadcast workflow start
        await manager.broadcast(json.dumps({
            "type": "workflow_started",
            "workflow": workflow_name,
            "timestamp": datetime.now().isoformat()
        }))
        
        # Run workflow in background task
        scheduler = JarvisScheduler(jarvis_system.config)
        asyncio.create_task(run_workflow_background(scheduler, workflow, workflow_name))
        
        return {"success": True, "message": f"Workflow {workflow_name} started"}
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

async def run_workflow_background(scheduler, workflow, workflow_name):
    """Run workflow in background and broadcast completion"""
    try:
        result = await scheduler._run_workflow(workflow)
        
        await manager.broadcast(json.dumps({
            "type": "workflow_completed",
            "workflow": workflow_name,
            "success": True,
            "timestamp": datetime.now().isoformat()
        }))
    except Exception as e:
        await manager.broadcast(json.dumps({
            "type": "workflow_completed",
            "workflow": workflow_name,
            "success": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }))

@app.get("/api/metrics")
async def api_get_metrics():
    """Get time series metrics data with real dashboard integration"""
    from metrics_system import get_dashboard_metrics
    
    try:
        # Get comprehensive metrics data
        dashboard_data = await get_dashboard_metrics()
        
        # Extract chart data
        charts_data = dashboard_data.get('charts_data', {})
        
        return {
            "dates": [item['date'] for item in charts_data.get('daily_commits', [])],
            "commits": [item['value'] for item in charts_data.get('daily_commits', [])],
            "focus_hours": [item['value'] for item in charts_data.get('daily_focus_hours', [])],
            "task_progress": [item['value'] for item in charts_data.get('task_progress', [])],
            "task_stats": dashboard_data.get('tasks', {}),
            "sprint_info": dashboard_data.get('sprint_info', {}),
            "reports": dashboard_data.get('reports', {})
        }
    except Exception as e:
        print(f"Error getting metrics: {e}")
        # Fallback to basic data
        sprint_data = load_sprint_data()
        daily_metrics = sprint_data.get('daily_metrics', {})
        
        dates = list(daily_metrics.keys())
        commits = [daily_metrics[date].get('commits', 0) for date in dates]
        focus_hours = [daily_metrics[date].get('focus_hours', 0) for date in dates]
        
        return {
            "dates": dates,
            "commits": commits,
            "focus_hours": focus_hours,
            "task_stats": task_system.get_task_statistics()
        }

@app.get("/api/reports/{report_type}")
async def api_get_report(report_type: str, report_id: str = "latest"):
    """Get specific report content"""
    from glob import glob
    import os
    
    try:
        outputs_dir = Path("../jarvis-data/outputs")
        
        # Define report type mappings to directories and file patterns
        report_mappings = {
            "sprint_coach": {
                "directory": "coaching_sessions",
                "pattern": "sprint_coach_*.md"
            },
            "coaching": {
                "directory": "coaching_sessions",
                "pattern": "coaching_*.md"
            },
            "morning_briefing": {
                "directory": "briefings",
                "pattern": "morning_brief*.md"
            },
            "goal_analysis": {
                "directory": "goal_analysis",
                "pattern": "goal_analysis_*.md"
            }
        }
        
        # Find the right directory and pattern
        mapping = report_mappings.get(report_type)
        if not mapping:
            # Try to find in general outputs directory
            pattern = f"*{report_type}*.md"
            search_paths = [outputs_dir / "**" / pattern]
        else:
            search_paths = [outputs_dir / mapping["directory"] / mapping["pattern"]]
        
        report_files = []
        for search_path in search_paths:
            report_files.extend(glob(str(search_path), recursive=True))
        
        if not report_files:
            raise HTTPException(status_code=404, detail=f"No {report_type} reports found")
        
        # Get the latest file if report_id is "latest"
        if report_id == "latest":
            report_file = max(report_files, key=os.path.getmtime)
        else:
            # Try to find specific report by ID (could be timestamp or filename)
            matching_files = [f for f in report_files if report_id in f]
            if not matching_files:
                raise HTTPException(status_code=404, detail=f"Report {report_id} not found")
            report_file = matching_files[0]
        
        # Read the report content
        with open(report_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Parse basic metadata
        file_name = Path(report_file).name
        file_stats = os.stat(report_file)
        created_time = datetime.fromtimestamp(file_stats.st_mtime)
        
        # Try to extract key insights from sprint coach reports
        insights = []
        recommendations = []
        
        if report_type == "sprint_coach":
            lines = content.split('\n')
            in_achievements = False
            in_risks = False
            in_recommendations = False
            
            for line in lines:
                line = line.strip()
                if "✅ Logros destacados" in line or "### ✅" in line:
                    in_achievements = True
                    continue
                elif "⚠️ Análisis de riesgos" in line or "### ⚠️" in line:
                    in_risks = True
                    in_achievements = False
                    continue
                elif "Acciones correctivas sugeridas" in line or "💡 Reflexión" in line:
                    in_recommendations = True
                    in_risks = False
                    continue
                elif line.startswith("###") or line.startswith("##"):
                    in_achievements = in_risks = in_recommendations = False
                
                if (in_achievements or in_risks) and line.startswith("- "):
                    insights.append(line[2:])  # Remove "- " prefix
                elif in_recommendations and (line.startswith("1. ") or line.startswith("2. ") or line.startswith("3. ")):
                    recommendations.append(line[3:])  # Remove number prefix
        
        return {
            "report_type": report_type,
            "report_id": report_id,
            "filename": file_name,
            "created_at": created_time.isoformat(),
            "content": content,
            "insights": insights[:5],  # Limit to top 5 insights
            "recommendations": recommendations[:3]  # Limit to top 3 recommendations
        }
        
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Report file not found")
    except Exception as e:
        print(f"Error loading report {report_type}: {e}")
        raise HTTPException(status_code=500, detail=f"Error loading report: {str(e)}")

# WebSocket endpoint
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)

if __name__ == "__main__":
    print("🚀 Starting Jarvis Web Interface...")
    print("📊 Dashboard will be available at: http://localhost:8000")
    print("\n📋 Available pages:")
    print("   • Dashboard: http://localhost:8000")
    print("   • Tasks: http://localhost:8000/tasks")
    print("   • Workflows: http://localhost:8000/workflows")  
    print("   • Reports: http://localhost:8000/reports")
    print("   • Settings: http://localhost:8000/settings")
    print("\n⏹️  To stop: Ctrl+C")
    print("="*60)
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )