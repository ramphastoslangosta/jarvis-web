#!/usr/bin/env python3
"""
Jarvis Web Interface - FastAPI Application
Main entry point for the web-based Jarvis control panel
"""

from fastapi import FastAPI, Request, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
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

# API Routes

@app.get("/api/status")
async def api_status():
    """Get system status"""
    return get_system_status()

@app.get("/api/dashboard")
async def api_dashboard():
    """Get dashboard data"""
    system_status = get_system_status()
    sprint_data = load_sprint_data()
    ready_tasks = task_system.get_ready_tasks()[:5]  # Top 5 ready tasks
    in_progress_tasks = task_system.get_tasks_by_status(TaskStatus.IN_PROGRESS)
    
    return {
        "system_status": system_status,
        "sprint_info": sprint_data.get('sprint_info', {}),
        "today_metrics": sprint_data.get('daily_metrics', {}).get('2025-09-10', {}),
        "ready_tasks": [
            {
                "id": task.id,
                "title": task.title,
                "priority": task.priority.value,
                "estimated_hours": task.estimated_hours,
                "type": task.type.value
            } for task in ready_tasks
        ],
        "active_tasks": [
            {
                "id": task.id,
                "title": task.title,
                "priority": task.priority.value,
                "started_at": task.started_at
            } for task in in_progress_tasks
        ]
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
    """Get time series metrics data"""
    sprint_data = load_sprint_data()
    daily_metrics = sprint_data.get('daily_metrics', {})
    
    # Format for charts
    dates = list(daily_metrics.keys())
    commits = [daily_metrics[date].get('commits', 0) for date in dates]
    focus_hours = [daily_metrics[date].get('focus_hours', 0) for date in dates]
    
    return {
        "dates": dates,
        "commits": commits,
        "focus_hours": focus_hours,
        "task_stats": task_system.get_task_statistics()
    }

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