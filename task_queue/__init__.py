"""
Task Queue — Manages async tasks like "have this ready by morning".
"""
import json
import os
import uuid
from datetime import datetime
from enum import Enum


class TaskStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class Task:
    """A single unit of work."""

    def __init__(self, description: str, deadline: str = None, priority: int = 5):
        self.id = str(uuid.uuid4())[:8]
        self.description = description
        self.deadline = deadline
        self.priority = priority
        self.status = TaskStatus.PENDING
        self.created_at = datetime.now().isoformat()
        self.started_at = None
        self.completed_at = None
        self.result = None
        self.error = None
        self.steps: list[dict] = []

    def to_dict(self) -> dict:
        return {
            "id": self.id, "description": self.description,
            "deadline": self.deadline, "priority": self.priority,
            "status": self.status.value, "created_at": self.created_at,
            "started_at": self.started_at, "completed_at": self.completed_at,
            "result": self.result, "error": self.error, "steps": self.steps,
        }

    def add_step(self, agent_name: str, action: str, result: str = ""):
        self.steps.append({
            "timestamp": datetime.now().isoformat(),
            "agent": agent_name, "action": action, "result": result,
        })


class TaskQueue:
    """Manages a queue of tasks."""

    def __init__(self, storage_dir: str = "./task_queue/storage"):
        self.storage_dir = storage_dir
        os.makedirs(storage_dir, exist_ok=True)
        self.tasks: dict[str, Task] = {}

    def add_task(self, description: str, deadline: str = None, priority: int = 5) -> Task:
        task = Task(description=description, deadline=deadline, priority=priority)
        self.tasks[task.id] = task
        self._save_task(task)
        print(f"📋 New task: [{task.id}] {description}")
        return task

    def get_next_task(self) -> Task | None:
        pending = [t for t in self.tasks.values() if t.status == TaskStatus.PENDING]
        if not pending:
            return None
        pending.sort(key=lambda t: t.priority)
        return pending[0]

    def start_task(self, task_id: str):
        task = self.tasks.get(task_id)
        if task:
            task.status = TaskStatus.RUNNING
            task.started_at = datetime.now().isoformat()
            self._save_task(task)

    def complete_task(self, task_id: str, result: str):
        task = self.tasks.get(task_id)
        if task:
            task.status = TaskStatus.COMPLETED
            task.completed_at = datetime.now().isoformat()
            task.result = result
            self._save_task(task)
            print(f"✅ Task completed: [{task_id}]")

    def fail_task(self, task_id: str, error: str):
        task = self.tasks.get(task_id)
        if task:
            task.status = TaskStatus.FAILED
            task.completed_at = datetime.now().isoformat()
            task.error = error
            self._save_task(task)
            print(f"❌ Task failed: [{task_id}] {error}")

    def get_all_tasks(self) -> list[dict]:
        return [t.to_dict() for t in self.tasks.values()]

    def get_task(self, task_id: str) -> Task | None:
        return self.tasks.get(task_id)

    def _save_task(self, task: Task):
        file_path = os.path.join(self.storage_dir, f"{task.id}.json")
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(task.to_dict(), f, ensure_ascii=False, indent=2)
