#!/usr/bin/env python3
"""
Sistema de Atomic Tasks para Jarvis
Convierte objetivos del sprint en tareas atómicas rastreables y actionables
"""

import yaml
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum
import uuid

class TaskPriority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high" 
    MEDIUM = "medium"
    LOW = "low"

class TaskStatus(str, Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    IN_REVIEW = "in_review"
    DONE = "done"
    CANCELLED = "cancelled"

class TaskType(str, Enum):
    FEATURE = "feature"
    BUG = "bug"
    REFACTOR = "refactor"
    DOCUMENTATION = "documentation"
    TESTING = "testing"
    DEPLOYMENT = "deployment"
    RESEARCH = "research"

@dataclass
class AtomicTask:
    """Representación de una tarea atómica"""
    id: str
    title: str
    description: str
    parent_objective_id: str
    type: TaskType
    priority: TaskPriority
    status: TaskStatus
    estimated_hours: float
    actual_hours: float = 0.0
    
    # Fechas
    created_at: str = ""
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    due_date: Optional[str] = None
    
    # Contexto
    tags: List[str] = None
    dependencies: List[str] = None  # IDs de tasks que deben completarse antes
    blocking: List[str] = None      # IDs de tasks que esta task bloquea
    
    # Tracking
    commits_associated: List[str] = None
    prs_associated: List[str] = None
    notes: List[str] = None
    
    # Criterios de completión
    acceptance_criteria: List[str] = None
    definition_of_done: List[str] = None
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []
        if self.dependencies is None:
            self.dependencies = []
        if self.blocking is None:
            self.blocking = []
        if self.commits_associated is None:
            self.commits_associated = []
        if self.prs_associated is None:
            self.prs_associated = []
        if self.notes is None:
            self.notes = []
        if self.acceptance_criteria is None:
            self.acceptance_criteria = []
        if self.definition_of_done is None:
            self.definition_of_done = []
        if not self.created_at:
            self.created_at = datetime.now().isoformat()

class AtomicTaskSystem:
    """Sistema principal para manejar atomic tasks"""
    
    def __init__(self, data_dir: Path = Path("../jarvis-data/data")):
        self.data_dir = data_dir
        self.tasks_file = data_dir / "atomic_tasks.json"
        self.sprint_file = data_dir / "current_sprint.yaml"
        self.tasks: Dict[str, AtomicTask] = {}
        
        # Crear directorio si no existe
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Cargar tasks existentes
        self.load_tasks()
    
    def load_tasks(self) -> None:
        """Carga tasks desde archivo JSON"""
        if self.tasks_file.exists():
            try:
                with open(self.tasks_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                self.tasks = {}
                for task_id, task_data in data.items():
                    # Convertir strings de vuelta a Enums
                    if 'type' in task_data:
                        task_data['type'] = TaskType(task_data['type'])
                    if 'priority' in task_data:
                        task_data['priority'] = TaskPriority(task_data['priority'])
                    if 'status' in task_data:
                        task_data['status'] = TaskStatus(task_data['status'])
                    
                    # Convertir dict a AtomicTask
                    task = AtomicTask(**task_data)
                    self.tasks[task_id] = task
                    
                print(f"✅ Cargadas {len(self.tasks)} atomic tasks")
            except Exception as e:
                print(f"⚠️ Error cargando tasks: {e}")
                self.tasks = {}
    
    def save_tasks(self) -> None:
        """Guarda tasks a archivo JSON"""
        try:
            # Convertir AtomicTask objects a dict
            data = {}
            for task_id, task in self.tasks.items():
                data[task_id] = asdict(task)
            
            with open(self.tasks_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                
            print(f"💾 Guardadas {len(self.tasks)} atomic tasks")
        except Exception as e:
            print(f"❌ Error guardando tasks: {e}")
    
    def generate_tasks_from_sprint(self) -> List[AtomicTask]:
        """Genera atomic tasks desde el sprint plan actual"""
        if not self.sprint_file.exists():
            print("❌ No se encontró current_sprint.yaml")
            return []
        
        try:
            with open(self.sprint_file, 'r', encoding='utf-8') as f:
                sprint_data = yaml.safe_load(f)
            
            generated_tasks = []
            objectives = sprint_data.get('objectives', [])
            
            for objective in objectives:
                obj_id = objective.get('id')
                obj_title = objective.get('title', 'Unknown Objective')
                obj_priority = objective.get('priority', 'medium')
                
                # Generar tasks específicas basadas en el tipo de objetivo
                if obj_id == "jarvis-completion":
                    tasks = self._generate_jarvis_completion_tasks(objective)
                elif obj_id == "productivity-improvement":
                    tasks = self._generate_productivity_tasks(objective)
                else:
                    tasks = self._generate_generic_tasks(objective)
                
                generated_tasks.extend(tasks)
            
            # También generar tasks desde las tareas pendientes del sprint
            pending_tasks = sprint_data.get('tasks', {}).get('pending', [])
            for pending in pending_tasks:
                task = self._create_task_from_description(pending, 'generic-objective')
                generated_tasks.append(task)
            
            return generated_tasks
            
        except Exception as e:
            print(f"❌ Error generando tasks desde sprint: {e}")
            return []
    
    def _generate_jarvis_completion_tasks(self, objective: Dict) -> List[AtomicTask]:
        """Genera tasks específicas para completar Jarvis"""
        tasks = []
        obj_id = objective.get('id')
        
        # Tasks basadas en features conocidas del sistema
        jarvis_tasks = [
            {
                "title": "Implementar WeatherAPI DataCollector",
                "description": "Completar integración con OpenWeatherMap API para datos meteorológicos",
                "type": TaskType.FEATURE,
                "priority": TaskPriority.HIGH,
                "estimated_hours": 3.0,
                "acceptance_criteria": [
                    "API key configurada correctamente",
                    "Manejo de errores implementado", 
                    "Datos mock como fallback",
                    "Tests unitarios pasando"
                ],
                "tags": ["api", "integration", "weather"]
            },
            {
                "title": "Optimizar GitHub DataCollector",
                "description": "Mejorar recolección de datos de múltiples repositorios",
                "type": TaskType.REFACTOR,
                "priority": TaskPriority.MEDIUM,
                "estimated_hours": 2.0,
                "acceptance_criteria": [
                    "Soporte para múltiples repos",
                    "Cache de datos para rate limiting",
                    "Métricas agregadas correctas"
                ],
                "tags": ["github", "optimization", "data-collection"]
            },
            {
                "title": "Implementar sistema de notificaciones",
                "description": "Sistema para enviar notificaciones de workflows completados",
                "type": TaskType.FEATURE,
                "priority": TaskPriority.LOW,
                "estimated_hours": 4.0,
                "acceptance_criteria": [
                    "Notificaciones por email configurables",
                    "Notificaciones desktop opcionales",
                    "Templates personalizables"
                ],
                "tags": ["notifications", "email", "desktop"]
            },
            {
                "title": "Crear testing framework completo",
                "description": "Setup de tests unitarios e integración para todo el sistema",
                "type": TaskType.TESTING,
                "priority": TaskPriority.HIGH,
                "estimated_hours": 6.0,
                "acceptance_criteria": [
                    "Tests unitarios para todos los módulos",
                    "Tests de integración para APIs",
                    "Coverage > 80%",
                    "CI/CD pipeline configurado"
                ],
                "tags": ["testing", "ci-cd", "quality"]
            },
            {
                "title": "Documentación completa del sistema",
                "description": "Crear documentación comprehensiva para usuarios y desarrolladores",
                "type": TaskType.DOCUMENTATION,
                "priority": TaskPriority.MEDIUM,
                "estimated_hours": 4.0,
                "acceptance_criteria": [
                    "README actualizado",
                    "Guía de instalación",
                    "Documentación de APIs",
                    "Ejemplos de configuración"
                ],
                "tags": ["documentation", "readme", "examples"]
            }
        ]
        
        for task_data in jarvis_tasks:
            task_id = str(uuid.uuid4())
            task = AtomicTask(
                id=task_id,
                title=task_data["title"],
                description=task_data["description"],
                parent_objective_id=obj_id,
                type=task_data["type"],
                priority=task_data["priority"],
                status=TaskStatus.TODO,
                estimated_hours=task_data["estimated_hours"],
                acceptance_criteria=task_data["acceptance_criteria"],
                tags=task_data["tags"]
            )
            tasks.append(task)
        
        return tasks
    
    def _generate_productivity_tasks(self, objective: Dict) -> List[AtomicTask]:
        """Genera tasks para mejora de productividad"""
        tasks = []
        obj_id = objective.get('id')
        
        productivity_tasks = [
            {
                "title": "Configurar métricas diarias automáticas",
                "description": "Automatizar recolección y tracking de métricas diarias de productividad",
                "type": TaskType.FEATURE,
                "priority": TaskPriority.HIGH,
                "estimated_hours": 2.0,
                "acceptance_criteria": [
                    "Métricas se capturan automáticamente",
                    "Almacenamiento persistente",
                    "Dashboard básico de visualización"
                ],
                "tags": ["automation", "metrics", "productivity"]
            },
            {
                "title": "Personalizar templates de coaching",
                "description": "Adaptar templates de sprint coaching a preferencias personales",
                "type": TaskType.REFACTOR,
                "priority": TaskPriority.MEDIUM,
                "estimated_hours": 1.5,
                "acceptance_criteria": [
                    "Templates reflejan estilo personal",
                    "Métricas relevantes incluidas",
                    "Formato optimizado para lectura"
                ],
                "tags": ["coaching", "templates", "personalization"]
            }
        ]
        
        for task_data in productivity_tasks:
            task_id = str(uuid.uuid4())
            task = AtomicTask(
                id=task_id,
                title=task_data["title"],
                description=task_data["description"],
                parent_objective_id=obj_id,
                type=task_data["type"],
                priority=task_data["priority"],
                status=TaskStatus.TODO,
                estimated_hours=task_data["estimated_hours"],
                acceptance_criteria=task_data["acceptance_criteria"],
                tags=task_data["tags"]
            )
            tasks.append(task)
        
        return tasks
    
    def _generate_generic_tasks(self, objective: Dict) -> List[AtomicTask]:
        """Genera tasks genéricas desde un objetivo"""
        tasks = []
        obj_id = objective.get('id', 'unknown')
        title = objective.get('title', 'Unknown Task')
        
        # Crear una task principal para el objetivo
        task_id = str(uuid.uuid4())
        task = AtomicTask(
            id=task_id,
            title=f"Completar: {title}",
            description=objective.get('description', ''),
            parent_objective_id=obj_id,
            type=TaskType.FEATURE,
            priority=TaskPriority.MEDIUM,
            status=TaskStatus.TODO,
            estimated_hours=4.0,
        )
        tasks.append(task)
        
        return tasks
    
    def _create_task_from_description(self, description: str, parent_id: str) -> AtomicTask:
        """Crea una atomic task desde una descripción de texto"""
        task_id = str(uuid.uuid4())
        
        # Inferir tipo y prioridad desde la descripción
        task_type = TaskType.FEATURE
        priority = TaskPriority.MEDIUM
        estimated_hours = 2.0
        
        if any(word in description.lower() for word in ['test', 'testing']):
            task_type = TaskType.TESTING
            estimated_hours = 3.0
        elif any(word in description.lower() for word in ['document', 'docs']):
            task_type = TaskType.DOCUMENTATION
            estimated_hours = 1.5
        elif any(word in description.lower() for word in ['bug', 'fix', 'error']):
            task_type = TaskType.BUG
            priority = TaskPriority.HIGH
        
        task = AtomicTask(
            id=task_id,
            title=description,
            description=f"Implementar: {description}",
            parent_objective_id=parent_id,
            type=task_type,
            priority=priority,
            status=TaskStatus.TODO,
            estimated_hours=estimated_hours
        )
        
        return task
    
    def add_task(self, task: AtomicTask) -> None:
        """Añade una nueva task al sistema"""
        self.tasks[task.id] = task
        self.save_tasks()
        print(f"➕ Task añadida: {task.title}")
    
    def update_task_status(self, task_id: str, new_status: TaskStatus) -> bool:
        """Actualiza el status de una task"""
        if task_id not in self.tasks:
            print(f"❌ Task no encontrada: {task_id}")
            return False
        
        task = self.tasks[task_id]
        old_status = task.status
        task.status = new_status
        
        # Actualizar timestamps
        now = datetime.now().isoformat()
        if new_status == TaskStatus.IN_PROGRESS and not task.started_at:
            task.started_at = now
        elif new_status == TaskStatus.DONE and not task.completed_at:
            task.completed_at = now
        
        self.save_tasks()
        print(f"✅ Task {task.title}: {old_status} → {new_status}")
        return True
    
    def get_tasks_by_status(self, status: TaskStatus) -> List[AtomicTask]:
        """Obtiene tasks filtradas por status"""
        return [task for task in self.tasks.values() if task.status == status]
    
    def get_tasks_by_priority(self, priority: TaskPriority) -> List[AtomicTask]:
        """Obtiene tasks filtradas por prioridad"""
        return [task for task in self.tasks.values() if task.priority == priority]
    
    def get_ready_tasks(self) -> List[AtomicTask]:
        """Obtiene tasks que están listas para trabajar (sin dependencies bloqueadas)"""
        ready_tasks = []
        
        for task in self.tasks.values():
            if task.status != TaskStatus.TODO:
                continue
            
            # Verificar si todas las dependencies están completas
            dependencies_met = True
            for dep_id in task.dependencies:
                if dep_id in self.tasks:
                    dep_task = self.tasks[dep_id]
                    if dep_task.status != TaskStatus.DONE:
                        dependencies_met = False
                        break
            
            if dependencies_met:
                ready_tasks.append(task)
        
        # Ordenar por prioridad
        priority_order = {
            TaskPriority.CRITICAL: 0,
            TaskPriority.HIGH: 1,
            TaskPriority.MEDIUM: 2,
            TaskPriority.LOW: 3
        }
        
        ready_tasks.sort(key=lambda t: priority_order.get(t.priority, 4))
        return ready_tasks
    
    def get_task_statistics(self) -> Dict[str, Any]:
        """Obtiene estadísticas del sistema de tasks"""
        total_tasks = len(self.tasks)
        if total_tasks == 0:
            return {"total": 0}
        
        stats = {
            "total": total_tasks,
            "by_status": {},
            "by_priority": {},
            "by_type": {},
            "total_estimated_hours": 0,
            "total_actual_hours": 0,
            "completion_rate": 0
        }
        
        for task in self.tasks.values():
            # Count by status
            status_str = task.status.value
            stats["by_status"][status_str] = stats["by_status"].get(status_str, 0) + 1
            
            # Count by priority
            priority_str = task.priority.value
            stats["by_priority"][priority_str] = stats["by_priority"].get(priority_str, 0) + 1
            
            # Count by type
            type_str = task.type.value
            stats["by_type"][type_str] = stats["by_type"].get(type_str, 0) + 1
            
            # Sum hours
            stats["total_estimated_hours"] += task.estimated_hours
            stats["total_actual_hours"] += task.actual_hours
        
        # Completion rate
        completed = stats["by_status"].get("done", 0)
        stats["completion_rate"] = (completed / total_tasks) * 100 if total_tasks > 0 else 0
        
        return stats
    
    def generate_daily_task_report(self) -> str:
        """Genera un reporte diario de tasks para incluir en workflows"""
        ready_tasks = self.get_ready_tasks()
        in_progress = self.get_tasks_by_status(TaskStatus.IN_PROGRESS)
        blocked = self.get_tasks_by_status(TaskStatus.BLOCKED)
        stats = self.get_task_statistics()
        
        report = []
        report.append("# 📋 Daily Task Report")
        report.append("")
        
        # Estadísticas generales
        report.append("## 📊 Estadísticas Generales")
        report.append(f"- **Total tasks**: {stats['total']}")
        report.append(f"- **Completion rate**: {stats['completion_rate']:.1f}%")
        report.append(f"- **Estimated hours remaining**: {stats['total_estimated_hours'] - stats['total_actual_hours']:.1f}h")
        report.append("")
        
        # Tasks in progress
        if in_progress:
            report.append("## 🔄 Tasks en Progreso")
            for task in in_progress:
                report.append(f"- **{task.title}** ({task.priority.value})")
                report.append(f"  - {task.description}")
                if task.started_at:
                    started = datetime.fromisoformat(task.started_at)
                    hours_working = (datetime.now() - started).total_seconds() / 3600
                    report.append(f"  - Working for: {hours_working:.1f}h")
            report.append("")
        
        # Ready tasks (top 5)
        if ready_tasks:
            report.append("## ✅ Next Tasks Ready (Top 5)")
            for task in ready_tasks[:5]:
                report.append(f"- **{task.title}** ({task.priority.value} - {task.estimated_hours}h)")
                report.append(f"  - {task.description}")
                if task.tags:
                    report.append(f"  - Tags: {', '.join(task.tags)}")
            report.append("")
        
        # Blocked tasks
        if blocked:
            report.append("## ⚠️ Blocked Tasks")
            for task in blocked:
                report.append(f"- **{task.title}**")
                report.append(f"  - {task.description}")
                if task.dependencies:
                    deps = [self.tasks.get(dep_id, {}).get('title', dep_id) for dep_id in task.dependencies]
                    report.append(f"  - Waiting for: {', '.join(deps)}")
            report.append("")
        
        return "\n".join(report)

def main():
    """Función principal para testing del sistema"""
    print("🚀 Inicializando Atomic Task System...")
    
    task_system = AtomicTaskSystem()
    
    # Generar tasks desde el sprint
    print("\n📋 Generando tasks desde sprint plan...")
    generated_tasks = task_system.generate_tasks_from_sprint()
    
    print(f"✅ Generadas {len(generated_tasks)} atomic tasks")
    
    # Añadir tasks al sistema
    for task in generated_tasks:
        task_system.add_task(task)
    
    # Generar reporte
    print("\n📊 Generando reporte diario...")
    report = task_system.generate_daily_task_report()
    
    # Guardar reporte
    report_file = Path("../jarvis-data/outputs/daily_task_report.md")
    report_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"💾 Reporte guardado: {report_file}")
    print("\n" + "="*60)
    print(report[:500] + "..." if len(report) > 500 else report)

if __name__ == "__main__":
    main()