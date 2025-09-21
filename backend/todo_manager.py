"""
Todo Manager - Core task management functionality for CYART
"""
import json
import uuid
from datetime import datetime
from enum import Enum
from dataclasses import dataclass, asdict
from typing import List, Optional, Dict, Any

class TaskPriority(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class TaskStatus(Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    WAITING_APPROVAL = "waiting_approval"

@dataclass
class Task:
    id: str
    description: str
    command: Optional[str]
    priority: TaskPriority
    status: TaskStatus
    created_at: str
    updated_at: str
    requires_approval: bool = False
    output: Optional[str] = None
    error: Optional[str] = None
    risk_level: Optional[str] = None

class TodoManager:
    def __init__(self, storage_file: str = "todo_tasks.json"):
        self.storage_file = storage_file
        self.tasks: Dict[str, Task] = {}
        self._load_tasks()

    def _load_tasks(self):
        """Load tasks from storage file"""
        try:
            with open(self.storage_file, 'r') as f:
                data = json.load(f)
                for task_data in data:
                    task = Task(
                        id=task_data['id'],
                        description=task_data['description'],
                        command=task_data.get('command'),
                        priority=TaskPriority(task_data['priority']),
                        status=TaskStatus(task_data['status']),
                        created_at=task_data['created_at'],
                        updated_at=task_data['updated_at'],
                        requires_approval=task_data.get('requires_approval', False),
                        output=task_data.get('output'),
                        error=task_data.get('error'),
                        risk_level=task_data.get('risk_level')
                    )
                    self.tasks[task.id] = task
        except (FileNotFoundError, json.JSONDecodeError, KeyError):
            # File doesn't exist or is corrupted, start fresh
            self.tasks = {}

    def _save_tasks(self):
        """Save tasks to storage file"""
        try:
            data = []
            for task in self.tasks.values():
                task_dict = asdict(task)
                task_dict['priority'] = task.priority.value
                task_dict['status'] = task.status.value
                data.append(task_dict)
            
            with open(self.storage_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Error saving tasks: {e}")

    def create_task(self, description: str, command: Optional[str] = None, 
                   priority: TaskPriority = TaskPriority.MEDIUM, 
                   requires_approval: bool = False, risk_level: Optional[str] = None) -> Task:
        """Create a new task"""
        task_id = str(uuid.uuid4())[:8]
        timestamp = datetime.now().isoformat()
        
        task = Task(
            id=task_id,
            description=description,
            command=command,
            priority=priority,
            status=TaskStatus.PENDING,
            created_at=timestamp,
            updated_at=timestamp,
            requires_approval=requires_approval,
            risk_level=risk_level
        )
        
        self.tasks[task_id] = task
        self._save_tasks()
        return task

    def get_task(self, task_id: str) -> Optional[Task]:
        """Get task by ID"""
        return self.tasks.get(task_id)

    def update_task_status(self, task_id: str, status: TaskStatus, 
                          output: Optional[str] = None, error: Optional[str] = None):
        """Update task status and output"""
        if task_id in self.tasks:
            task = self.tasks[task_id]
            task.status = status
            task.updated_at = datetime.now().isoformat()
            if output is not None:
                task.output = output
            if error is not None:
                task.error = error
            self._save_tasks()

    def get_pending_tasks(self) -> List[Task]:
        """Get all pending tasks"""
        return [task for task in self.tasks.values() if task.status == TaskStatus.PENDING]

    def get_executable_tasks(self) -> List[Task]:
        """Get tasks that can be executed (pending and not requiring approval)"""
        return [task for task in self.tasks.values() 
                if task.status == TaskStatus.PENDING and not task.requires_approval]

    def get_tasks_by_status(self, status: TaskStatus) -> List[Task]:
        """Get tasks by status"""
        return [task for task in self.tasks.values() if task.status == status]

    def get_all_tasks(self) -> List[Task]:
        """Get all tasks"""
        return list(self.tasks.values())

    def delete_task(self, task_id: str) -> bool:
        """Delete a task"""
        if task_id in self.tasks:
            del self.tasks[task_id]
            self._save_tasks()
            return True
        return False

    def clear_completed_tasks(self):
        """Clear all completed tasks"""
        self.tasks = {k: v for k, v in self.tasks.items() if v.status != TaskStatus.COMPLETED}
        self._save_tasks()

    def get_task_summary(self) -> Dict[str, int]:
        """Get summary of tasks by status"""
        summary = {
            'total': len(self.tasks),
            'pending': 0,
            'in_progress': 0,
            'completed': 0,
            'failed': 0,
            'cancelled': 0,
            'waiting_approval': 0
        }
        
        for task in self.tasks.values():
            if task.status == TaskStatus.PENDING:
                summary['pending'] += 1
            elif task.status == TaskStatus.IN_PROGRESS:
                summary['in_progress'] += 1
            elif task.status == TaskStatus.COMPLETED:
                summary['completed'] += 1
            elif task.status == TaskStatus.FAILED:
                summary['failed'] += 1
            elif task.status == TaskStatus.CANCELLED:
                summary['cancelled'] += 1
            elif task.status == TaskStatus.WAITING_APPROVAL:
                summary['waiting_approval'] += 1
        
        return summary

    def format_task_list(self) -> str:
        """Format tasks for display"""
        if not self.tasks:
            return "No tasks available."
        
        lines = []
        for task in sorted(self.tasks.values(), key=lambda t: t.created_at, reverse=True):
            status_icon = {
                TaskStatus.PENDING: "⏳",
                TaskStatus.IN_PROGRESS: "🔄",
                TaskStatus.COMPLETED: "✅",
                TaskStatus.FAILED: "❌",
                TaskStatus.CANCELLED: "🚫",
                TaskStatus.WAITING_APPROVAL: "⏸️"
            }.get(task.status, "❓")
            
            priority_icon = {
                TaskPriority.LOW: "🟢",
                TaskPriority.MEDIUM: "🟡",
                TaskPriority.HIGH: "🟠",
                TaskPriority.CRITICAL: "🔴"
            }.get(task.priority, "⚪")
            
            lines.append(f"{status_icon} [{task.id}] {priority_icon} {task.description}")
            if task.command:
                lines.append(f"    💻 {task.command}")
            
        return "\n".join(lines)

    def to_dict(self) -> Dict[str, Any]:
        """Convert all tasks to dictionary format"""
        result = {}
        for task_id, task in self.tasks.items():
            task_dict = asdict(task)
            task_dict['priority'] = task.priority.value
            task_dict['status'] = task.status.value
            result[task_id] = task_dict
        return result
