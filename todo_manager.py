# todo_manager.py
import json
from typing import List, Dict, Optional
from datetime import datetime
from enum import Enum

class TaskStatus(Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    WAITING_APPROVAL = "waiting_approval"

class TaskPriority(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class Task:
    def __init__(self, id: str, description: str, command: str = None, 
                 priority: TaskPriority = TaskPriority.MEDIUM, 
                 requires_approval: bool = False, risk_level: str = "LOW"):
        self.id = id
        self.description = description
        self.command = command
        self.priority = priority
        self.status = TaskStatus.PENDING
        self.requires_approval = requires_approval
        self.risk_level = risk_level
        self.created_at = datetime.now().isoformat()
        self.started_at = None
        self.completed_at = None
        self.output = None
        self.error = None
        self.dependencies = []
        self.estimated_time = None

    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'description': self.description,
            'command': self.command,
            'priority': self.priority.value,
            'status': self.status.value,
            'requires_approval': self.requires_approval,
            'risk_level': self.risk_level,
            'created_at': self.created_at,
            'started_at': self.started_at,
            'completed_at': self.completed_at,
            'output': self.output,
            'error': self.error,
            'dependencies': self.dependencies,
            'estimated_time': self.estimated_time
        }

    @classmethod
    def from_dict(cls, data: Dict):
        task = cls(
            id=data['id'],
            description=data['description'],
            command=data.get('command'),
            priority=TaskPriority(data['priority']),
            requires_approval=data.get('requires_approval', False),
            risk_level=data.get('risk_level', 'LOW')
        )
        task.status = TaskStatus(data['status'])
        task.created_at = data['created_at']
        task.started_at = data.get('started_at')
        task.completed_at = data.get('completed_at')
        task.output = data.get('output')
        task.error = data.get('error')
        task.dependencies = data.get('dependencies', [])
        task.estimated_time = data.get('estimated_time')
        return task

class TodoManager:
    def __init__(self, save_file: str = "todo_tasks.json"):
        self.save_file = save_file
        self.tasks: List[Task] = []
        self.current_task_id = 0
        self.load_tasks()

    def load_tasks(self):
        """Load tasks from file"""
        try:
            with open(self.save_file, 'r') as f:
                data = json.load(f)
                self.tasks = [Task.from_dict(task_data) for task_data in data.get('tasks', [])]
                self.current_task_id = data.get('current_task_id', 0)
        except FileNotFoundError:
            self.tasks = []
            self.current_task_id = 0
        except Exception as e:
            print(f"Error loading tasks: {e}")
            self.tasks = []
            self.current_task_id = 0

    def save_tasks(self):
        """Save tasks to file"""
        try:
            data = {
                'tasks': [task.to_dict() for task in self.tasks],
                'current_task_id': self.current_task_id
            }
            with open(self.save_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Error saving tasks: {e}")

    def create_task(self, description: str, command: str = None, 
                   priority: TaskPriority = TaskPriority.MEDIUM, 
                   requires_approval: bool = False, risk_level: str = "LOW",
                   dependencies: List[str] = None) -> Task:
        """Create a new task"""
        self.current_task_id += 1
        task = Task(
            id=f"task_{self.current_task_id}",
            description=description,
            command=command,
            priority=priority,
            requires_approval=requires_approval,
            risk_level=risk_level
        )
        if dependencies:
            task.dependencies = dependencies
        
        self.tasks.append(task)
        self.save_tasks()
        return task

    def get_task(self, task_id: str) -> Optional[Task]:
        """Get task by ID"""
        for task in self.tasks:
            if task.id == task_id:
                return task
        return None

    def update_task_status(self, task_id: str, status: TaskStatus, 
                          output: str = None, error: str = None):
        """Update task status"""
        task = self.get_task(task_id)
        if task:
            task.status = status
            if status == TaskStatus.IN_PROGRESS and not task.started_at:
                task.started_at = datetime.now().isoformat()
            elif status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
                task.completed_at = datetime.now().isoformat()
            
            if output:
                task.output = output
            if error:
                task.error = error
            
            self.save_tasks()
            return True
        return False

    def get_pending_tasks(self) -> List[Task]:
        """Get all pending tasks"""
        return [task for task in self.tasks if task.status == TaskStatus.PENDING]

    def get_tasks_waiting_approval(self) -> List[Task]:
        """Get tasks waiting for approval"""
        return [task for task in self.tasks if task.status == TaskStatus.WAITING_APPROVAL]

    def get_executable_tasks(self) -> List[Task]:
        """Get tasks that can be executed (no dependencies or dependencies completed)"""
        executable = []
        for task in self.get_pending_tasks():
            if not task.dependencies:
                executable.append(task)
            else:
                # Check if all dependencies are completed
                deps_completed = True
                for dep_id in task.dependencies:
                    dep_task = self.get_task(dep_id)
                    if not dep_task or dep_task.status != TaskStatus.COMPLETED:
                        deps_completed = False
                        break
                if deps_completed:
                    executable.append(task)
        
        # Sort by priority
        priority_order = {
            TaskPriority.CRITICAL: 0,
            TaskPriority.HIGH: 1,
            TaskPriority.MEDIUM: 2,
            TaskPriority.LOW: 3
        }
        executable.sort(key=lambda t: priority_order[t.priority])
        return executable

    def clear_completed_tasks(self):
        """Remove completed and cancelled tasks"""
        self.tasks = [task for task in self.tasks if task.status not in 
                     [TaskStatus.COMPLETED, TaskStatus.CANCELLED]]
        self.save_tasks()

    def get_task_summary(self) -> Dict:
        """Get summary of all tasks"""
        summary = {
            'total': len(self.tasks),
            'pending': 0,
            'in_progress': 0,
            'completed': 0,
            'failed': 0,
            'cancelled': 0,
            'waiting_approval': 0
        }
        
        for task in self.tasks:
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

    def format_task_list(self, tasks: List[Task] = None) -> str:
        """Format task list for display"""
        if tasks is None:
            tasks = self.tasks
        
        if not tasks:
            return "No tasks found."
        
        formatted = []
        for task in tasks:
            status_emoji = {
                TaskStatus.PENDING: "⏳",
                TaskStatus.IN_PROGRESS: "🔄",
                TaskStatus.COMPLETED: "✅",
                TaskStatus.FAILED: "❌",
                TaskStatus.CANCELLED: "🚫",
                TaskStatus.WAITING_APPROVAL: "⏸️"
            }
            
            priority_emoji = {
                TaskPriority.LOW: "🟢",
                TaskPriority.MEDIUM: "🟡", 
                TaskPriority.HIGH: "🟠",
                TaskPriority.CRITICAL: "🔴"
            }
            
            risk_emoji = {
                "LOW": "🟢",
                "MEDIUM": "🟡",
                "HIGH": "🔴"
            }
            
            line = f"{status_emoji[task.status]} {priority_emoji[task.priority]} {risk_emoji.get(task.risk_level, '⚪')} [{task.id}] {task.description}"
            if task.command:
                line += f"\n   Command: {task.command}"
            if task.dependencies:
                line += f"\n   Dependencies: {', '.join(task.dependencies)}"
            
            formatted.append(line)
        
        return "\n\n".join(formatted)
