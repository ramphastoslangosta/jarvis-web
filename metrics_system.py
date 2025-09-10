#!/usr/bin/env python3
"""
Metrics System for Jarvis Web Interface
======================================

This module handles persistence, tracking, and aggregation of metrics
for the dashboard and reporting system.
"""

import json
import yaml
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
import asyncio

from jarvis_system import DataCollectors
from atomic_task_system import AtomicTaskSystem, TaskStatus


@dataclass
class DailyMetrics:
    """Daily metrics data structure"""
    date: str
    commits: int = 0
    prs_created: int = 0
    prs_reviewed: int = 0
    issues_closed: int = 0
    focus_hours: float = 0.0
    tasks_completed: int = 0
    tasks_created: int = 0
    calendar_events: int = 0
    workflow_executions: int = 0
    velocity_score: int = 0
    satisfaction_score: int = 0
    notes: str = ""
    achievements: List[str] = None
    blockers: List[str] = None

    def __post_init__(self):
        if self.achievements is None:
            self.achievements = []
        if self.blockers is None:
            self.blockers = []


class MetricsSystem:
    """Main metrics persistence and aggregation system"""
    
    def __init__(self, data_dir: Path = Path("../jarvis-data")):
        self.data_dir = data_dir
        self.sprint_file = data_dir / "data" / "current_sprint.yaml"
        self.metrics_file = data_dir / "data" / "metrics_history.json"
        self.reports_dir = data_dir / "outputs"
        
        # Initialize task system
        self.task_system = AtomicTaskSystem(data_dir / "data")
        
        # Ensure directories exist
        self.data_dir.mkdir(parents=True, exist_ok=True)
        (self.data_dir / "data").mkdir(parents=True, exist_ok=True)
        
    def load_sprint_data(self) -> Dict[str, Any]:
        """Load current sprint data"""
        if self.sprint_file.exists():
            with open(self.sprint_file, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
        return {}
    
    def save_sprint_data(self, data: Dict[str, Any]) -> None:
        """Save sprint data to YAML file"""
        with open(self.sprint_file, 'w', encoding='utf-8') as f:
            yaml.dump(data, f, default_flow_style=False, allow_unicode=True)
    
    def load_metrics_history(self) -> Dict[str, Any]:
        """Load historical metrics data"""
        if self.metrics_file.exists():
            with open(self.metrics_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {"daily_metrics": {}, "weekly_summaries": {}, "last_updated": None}
    
    def save_metrics_history(self, data: Dict[str, Any]) -> None:
        """Save metrics history to JSON file"""
        data["last_updated"] = datetime.now().isoformat()
        with open(self.metrics_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    async def collect_current_metrics(self) -> DailyMetrics:
        """Collect current day metrics from all sources"""
        today = datetime.now().strftime("%Y-%m-%d")
        
        # Get GitHub data
        config_data = await DataCollectors.load_config_data()
        repos = []
        if "github" in config_data and "repositories" in config_data["github"]:
            repos = [f"{repo['owner']}/{repo['name']}" for repo in config_data["github"]["repositories"]]
        
        github_data = await DataCollectors.collect_github_activity(repos, days=1)
        
        # Get calendar data
        calendar_data = await DataCollectors.collect_calendar_events(24)
        
        # Get task system data
        task_stats = self.task_system.get_task_statistics()
        completed_today = len([
            task for task in self.task_system.tasks.values() 
            if task.completed_at and task.completed_at.startswith(today)
        ])
        
        created_today = len([
            task for task in self.task_system.tasks.values() 
            if task.created_at and task.created_at.startswith(today)
        ])
        
        return DailyMetrics(
            date=today,
            commits=github_data.get("commits_today", 0),
            prs_created=github_data.get("prs_open", 0),
            issues_closed=github_data.get("issues_assigned", 0),
            tasks_completed=completed_today,
            tasks_created=created_today,
            calendar_events=len(calendar_data.get("meetings_today", [])),
            focus_hours=calendar_data.get("focus_time_available", 0) / 60.0,  # Convert to hours
        )
    
    def update_daily_metrics(self, metrics: DailyMetrics) -> None:
        """Update daily metrics in both sprint data and history"""
        
        # Update sprint data
        sprint_data = self.load_sprint_data()
        if "daily_metrics" not in sprint_data:
            sprint_data["daily_metrics"] = {}
        
        sprint_data["daily_metrics"][metrics.date] = asdict(metrics)
        self.save_sprint_data(sprint_data)
        
        # Update metrics history
        history = self.load_metrics_history()
        history["daily_metrics"][metrics.date] = asdict(metrics)
        self.save_metrics_history(history)
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        """Generate comprehensive dashboard data"""
        sprint_data = self.load_sprint_data()
        history = self.load_metrics_history()
        task_stats = self.task_system.get_task_statistics()
        
        # Calculate current sprint progress
        sprint_info = sprint_data.get("sprint_info", {})
        objectives = sprint_data.get("objectives", [])
        daily_metrics = sprint_data.get("daily_metrics", {})
        
        # Get today's metrics
        today = datetime.now().strftime("%Y-%m-%d")
        today_metrics = daily_metrics.get(today, {})
        
        # Calculate sprint statistics
        total_objectives = len(objectives)
        completed_objectives = len([obj for obj in objectives if obj.get("status") == "completed"])
        in_progress_objectives = len([obj for obj in objectives if obj.get("status") == "in_progress"])
        
        # Calculate average daily metrics for the sprint
        sprint_days = list(daily_metrics.keys())
        avg_commits = sum(day.get("commits", 0) for day in daily_metrics.values()) / max(len(sprint_days), 1)
        avg_focus_hours = sum(day.get("focus_hours", 0) for day in daily_metrics.values()) / max(len(sprint_days), 1)
        
        # Get recent achievements and blockers
        recent_achievements = []
        recent_blockers = []
        
        for day_data in list(daily_metrics.values())[-3:]:  # Last 3 days
            recent_achievements.extend(day_data.get("achievements", []))
            recent_blockers.extend(day_data.get("blockers", []))
        
        # Calculate sprint health
        days_elapsed = len(sprint_days)
        sprint_duration = sprint_info.get("duration_days", 14)
        progress_percentage = sum(obj.get("progress_percentage", 0) for obj in objectives) / max(total_objectives, 1)
        expected_progress = (days_elapsed / sprint_duration) * 100
        health_score = min(100, (progress_percentage / max(expected_progress, 1)) * 100)
        
        return {
            "system_status": {
                "status": "healthy" if health_score > 70 else "warning" if health_score > 50 else "critical",
                "health_score": round(health_score, 1),
                "last_updated": datetime.now().isoformat()
            },
            "sprint_info": {
                "name": sprint_info.get("name", "Current Sprint"),
                "progress": round(progress_percentage, 1),
                "days_remaining": max(0, sprint_duration - days_elapsed),
                "days_elapsed": days_elapsed,
                "total_days": sprint_duration,
                "theme": sprint_info.get("theme", "")
            },
            "objectives": {
                "total": total_objectives,
                "completed": completed_objectives,
                "in_progress": in_progress_objectives,
                "planned": total_objectives - completed_objectives - in_progress_objectives
            },
            "tasks": {
                "total": task_stats.get("total", 0),
                "completed": task_stats.get("by_status", {}).get("done", 0),
                "in_progress": task_stats.get("by_status", {}).get("in_progress", 0),
                "ready": len(self.task_system.get_ready_tasks()),
                "completion_rate": round(task_stats.get("completion_rate", 0), 1)
            },
            "today_metrics": {
                "commits": today_metrics.get("commits", 0),
                "tasks_completed": today_metrics.get("tasks_completed", 0),
                "calendar_events": today_metrics.get("calendar_events", 0),
                "focus_hours": today_metrics.get("focus_hours", 0),
                "velocity_score": today_metrics.get("velocity_score", 0),
                "satisfaction_score": today_metrics.get("satisfaction_score", 0)
            },
            "averages": {
                "daily_commits": round(avg_commits, 1),
                "daily_focus_hours": round(avg_focus_hours, 1)
            },
            "recent_activity": {
                "achievements": recent_achievements[-5:],  # Last 5 achievements
                "blockers": recent_blockers[-3:],  # Last 3 blockers
                "ready_tasks": [
                    {
                        "id": task.id,
                        "title": task.title,
                        "priority": task.priority.value,
                        "type": task.type.value,
                        "estimated_hours": task.estimated_hours
                    }
                    for task in self.task_system.get_ready_tasks()[:5]
                ],
                "active_tasks": [
                    {
                        "id": task.id,
                        "title": task.title,
                        "priority": task.priority.value,
                        "type": task.type.value,
                        "started_at": task.started_at
                    }
                    for task in self.task_system.get_tasks_by_status(TaskStatus.IN_PROGRESS)
                ]
            },
            "charts_data": {
                "daily_commits": [
                    {"date": date, "value": metrics.get("commits", 0)}
                    for date, metrics in daily_metrics.items()
                ],
                "daily_focus_hours": [
                    {"date": date, "value": metrics.get("focus_hours", 0)}
                    for date, metrics in daily_metrics.items()
                ],
                "task_progress": [
                    {"date": date, "value": metrics.get("tasks_completed", 0)}
                    for date, metrics in daily_metrics.items()
                ]
            }
        }
    
    def get_reports_summary(self) -> Dict[str, Any]:
        """Get summary of generated reports and outputs"""
        reports_summary = {
            "briefings": [],
            "coaching_sessions": [],
            "goal_analysis": [],
            "tracking_reports": [],
            "other_reports": [],
            "total_reports": 0,
            "last_briefing": None,
            "last_coaching": None,
            "last_tracking": None
        }
        
        try:
            # Scan briefings
            briefings_dir = self.reports_dir / "briefings"
            if briefings_dir.exists():
                briefings = list(briefings_dir.glob("*.md"))
                briefings.sort(key=lambda x: x.stat().st_mtime, reverse=True)
                reports_summary["briefings"] = [
                    {
                        "filename": f.name,
                        "created": datetime.fromtimestamp(f.stat().st_mtime).isoformat(),
                        "size": f.stat().st_size
                    }
                    for f in briefings[:10]  # Last 10
                ]
                if briefings:
                    reports_summary["last_briefing"] = datetime.fromtimestamp(briefings[0].stat().st_mtime).isoformat()
            
            # Scan coaching sessions
            coaching_dir = self.reports_dir / "coaching_sessions"
            if coaching_dir.exists():
                coaching_files = list(coaching_dir.glob("*.md"))
                coaching_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
                reports_summary["coaching_sessions"] = [
                    {
                        "filename": f.name,
                        "created": datetime.fromtimestamp(f.stat().st_mtime).isoformat(),
                        "size": f.stat().st_size
                    }
                    for f in coaching_files[:10]  # Last 10
                ]
                if coaching_files:
                    reports_summary["last_coaching"] = datetime.fromtimestamp(coaching_files[0].stat().st_mtime).isoformat()
            
            # Scan goal analysis
            goal_dir = self.reports_dir / "goal_analysis"
            if goal_dir.exists():
                goal_files = list(goal_dir.glob("*.md"))
                reports_summary["goal_analysis"] = [
                    {
                        "filename": f.name,
                        "created": datetime.fromtimestamp(f.stat().st_mtime).isoformat(),
                        "size": f.stat().st_size
                    }
                    for f in goal_files[:10]  # Last 10
                ]
            
            # Scan tracking reports
            tracking_dir = self.reports_dir / "tracking_reports"
            if tracking_dir.exists():
                tracking_files = list(tracking_dir.glob("*.md"))
                tracking_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
                reports_summary["tracking_reports"] = [
                    {
                        "filename": f.name,
                        "created": datetime.fromtimestamp(f.stat().st_mtime).isoformat(),
                        "size": f.stat().st_size
                    }
                    for f in tracking_files[:10]  # Last 10
                ]
                if tracking_files:
                    reports_summary["last_tracking"] = datetime.fromtimestamp(tracking_files[0].stat().st_mtime).isoformat()
            
            # Scan for other markdown files (like daily_task_report.md)
            other_files = []
            for f in self.reports_dir.glob("*.md"):
                if f.name not in ["README.md", "index.md"]:
                    other_files.append(f)
            
            other_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
            reports_summary["other_reports"] = [
                {
                    "filename": f.name,
                    "created": datetime.fromtimestamp(f.stat().st_mtime).isoformat(),
                    "size": f.stat().st_size
                }
                for f in other_files[:5]  # Last 5 other reports
            ]
            
            reports_summary["total_reports"] = (
                len(reports_summary["briefings"]) + 
                len(reports_summary["coaching_sessions"]) + 
                len(reports_summary["goal_analysis"]) +
                len(reports_summary["tracking_reports"]) +
                len(reports_summary["other_reports"])
            )
            
        except Exception as e:
            print(f"Error scanning reports: {e}")
        
        return reports_summary
    
    async def refresh_all_metrics(self) -> Dict[str, Any]:
        """Refresh all metrics and return complete dashboard data"""
        
        # Collect current metrics
        current_metrics = await self.collect_current_metrics()
        
        # Update persistent storage
        self.update_daily_metrics(current_metrics)
        
        # Generate dashboard data
        dashboard_data = self.get_dashboard_data()
        
        # Add reports summary
        dashboard_data["reports"] = self.get_reports_summary()
        
        return dashboard_data


# Utility function for the web interface
async def get_dashboard_metrics() -> Dict[str, Any]:
    """Main function to get dashboard data for the web interface"""
    metrics_system = MetricsSystem()
    return await metrics_system.refresh_all_metrics()


# Testing function
if __name__ == "__main__":
    async def test_metrics():
        print("🧪 Testing Metrics System...")
        
        metrics_system = MetricsSystem()
        
        # Test data collection
        current_metrics = await metrics_system.collect_current_metrics()
        print(f"📊 Current metrics: {current_metrics}")
        
        # Test dashboard data generation
        dashboard_data = await metrics_system.refresh_all_metrics()
        print(f"📋 Dashboard data keys: {list(dashboard_data.keys())}")
        print(f"🎯 Sprint progress: {dashboard_data['sprint_info']['progress']}%")
        print(f"📈 Today's commits: {dashboard_data['today_metrics']['commits']}")
        print(f"✅ Tasks completed: {dashboard_data['tasks']['completed']}")
        
    asyncio.run(test_metrics())
