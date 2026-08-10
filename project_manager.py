import json
import os
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict, field
import hashlib


@dataclass
class TimeEntry:
    """Represents a single time entry for a task."""
    id: str
    start_time: str
    end_time: str
    duration_minutes: float
    description: str = ""
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    @classmethod
    def create(cls, start_time: datetime, end_time: datetime, description: str = "") -> 'TimeEntry':
        duration = (end_time - start_time).total_seconds() / 60.0
        return cls(
            id=str(uuid.uuid4())[:8],
            start_time=start_time.isoformat(),
            end_time=end_time.isoformat(),
            duration_minutes=round(duration, 2),
            description=description
        )

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> 'TimeEntry':
        return cls(**data)


@dataclass
class Task:
    """Represents a task with multiple time entries."""
    id: str
    title: str
    description: str = ""
    status: str = "pending"  # pending, in_progress, completed, archived
    priority: str = "medium"  # low, medium, high
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    due_date: Optional[str] = None
    time_entries: List[TimeEntry] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    subtasks: List[str] = field(default_factory=list)  # List of task IDs

    @classmethod
    def create(cls, title: str, description: str = "", priority: str = "medium",
               due_date: Optional[datetime] = None, tags: List[str] = None) -> 'Task':
        return cls(
            id=str(uuid.uuid4())[:8],
            title=title,
            description=description,
            priority=priority,
            due_date=due_date.isoformat() if due_date else None,
            tags=tags or []
        )

    def add_time_entry(self, start_time: datetime, end_time: datetime,
                       description: str = "") -> TimeEntry:
        entry = TimeEntry.create(start_time, end_time, description)
        self.time_entries.append(entry)
        self.updated_at = datetime.now().isoformat()
        return entry

    def get_total_time(self) -> float:
        """Get total time spent on this task in minutes."""
        return sum(entry.duration_minutes for entry in self.time_entries)

    def get_total_time_hours(self) -> float:
        """Get total time spent on this task in hours."""
        return round(self.get_total_time() / 60.0, 2)

    def to_dict(self) -> dict:
        data = asdict(self)
        data['time_entries'] = [entry.to_dict() for entry in self.time_entries]
        return data

    @classmethod
    def from_dict(cls, data: dict) -> 'Task':
        time_entries = [TimeEntry.from_dict(te) for te in data.get('time_entries', [])]
        data = {k: v for k, v in data.items() if k != 'time_entries'}
        task = cls(**data)
        task.time_entries = time_entries
        return task


@dataclass
class Folder:
    """Represents a folder containing tasks."""
    id: str
    name: str
    description: str = ""
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    task_ids: List[str] = field(default_factory=list)
    parent_folder_id: Optional[str] = None

    @classmethod
    def create(cls, name: str, description: str = "", parent_folder_id: Optional[str] = None) -> 'Folder':
        return cls(
            id=str(uuid.uuid4())[:8],
            name=name,
            description=description,
            parent_folder_id=parent_folder_id
        )

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> 'Folder':
        return cls(**data)


class ProjectManager:
    """Main project management system."""
    
    def __init__(self, data_file: str = "project_data.json"):
        self.data_file = data_file
        self.tasks: Dict[str, Task] = {}
        self.folders: Dict[str, Folder] = {}
        self.load_data()

    def load_data(self) -> None:
        """Load data from JSON file."""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r') as f:
                    data = json.load(f)
                
                # Load tasks
                self.tasks = {}
                for task_id, task_data in data.get('tasks', {}).items():
                    self.tasks[task_id] = Task.from_dict(task_data)
                
                # Load folders
                self.folders = {}
                for folder_id, folder_data in data.get('folders', {}).items():
                    self.folders[folder_id] = Folder.from_dict(folder_data)
                    
                print(f"✅ Loaded {len(self.tasks)} tasks and {len(self.folders)} folders from {self.data_file}")
            except Exception as e:
                print(f"⚠️ Error loading data: {e}")
                self.tasks = {}
                self.folders = {}

    def save_data(self) -> None:
        """Save data to JSON file."""
        data = {
            'tasks': {task_id: task.to_dict() for task_id, task in self.tasks.items()},
            'folders': {folder_id: folder.to_dict() for folder_id, folder in self.folders.items()}
        }
        with open(self.data_file, 'w') as f:
            json.dump(data, f, indent=2)
        print(f"💾 Data saved to {self.data_file}")

    # ==================== Folder Operations ====================

    def create_folder(self, name: str, description: str = "", parent_folder_id: Optional[str] = None) -> Folder:
        """Create a new folder."""
        if parent_folder_id and parent_folder_id not in self.folders:
            raise ValueError(f"Parent folder '{parent_folder_id}' not found")
        
        folder = Folder.create(name, description, parent_folder_id)
        self.folders[folder.id] = folder
        self.save_data()
        print(f"📁 Created folder: {name} (ID: {folder.id})")
        return folder

    def get_folder(self, folder_id: str) -> Optional[Folder]:
        """Get a folder by ID."""
        return self.folders.get(folder_id)

    def get_folder_by_name(self, name: str) -> Optional[Folder]:
        """Get a folder by name."""
        for folder in self.folders.values():
            if folder.name.lower() == name.lower():
                return folder
        return None

    def list_folders(self) -> List[Folder]:
        """List all folders."""
        return list(self.folders.values())

    def delete_folder(self, folder_id: str, move_tasks: bool = True) -> None:
        """Delete a folder and optionally move tasks to parent folder."""
        if folder_id not in self.folders:
            raise ValueError(f"Folder '{folder_id}' not found")
        
        folder = self.folders[folder_id]
        
        if move_tasks and folder.parent_folder_id:
            # Move tasks to parent folder
            parent = self.folders.get(folder.parent_folder_id)
            if parent:
                parent.task_ids.extend(folder.task_ids)
                for task_id in folder.task_ids:
                    if task_id in self.tasks:
                        # Update task's folder reference if needed
                        pass
        elif move_tasks:
            # No parent folder, tasks become orphaned
            print(f"⚠️ No parent folder for '{folder.name}', tasks will remain in system")
        
        del self.folders[folder_id]
        self.save_data()
        print(f"🗑️ Deleted folder: {folder.name}")

    # ==================== Task Operations ====================

    def create_task(self, title: str, description: str = "", priority: str = "medium",
                    due_date: Optional[datetime] = None, folder_id: Optional[str] = None,
                    tags: List[str] = None) -> Task:
        """Create a new task."""
        if folder_id and folder_id not in self.folders:
            raise ValueError(f"Folder '{folder_id}' not found")
        
        task = Task.create(title, description, priority, due_date, tags)
        self.tasks[task.id] = task
        
        if folder_id:
            self.folders[folder_id].task_ids.append(task.id)
        
        self.save_data()
        print(f"✅ Created task: {title} (ID: {task.id})")
        return task

    def get_task(self, task_id: str) -> Optional[Task]:
        """Get a task by ID."""
        return self.tasks.get(task_id)

    def get_task_by_title(self, title: str) -> Optional[Task]:
        """Get a task by title (exact match)."""
        for task in self.tasks.values():
            if task.title.lower() == title.lower():
                return task
        return None

    def list_tasks(self, folder_id: Optional[str] = None, status: Optional[str] = None,
                   priority: Optional[str] = None, tag: Optional[str] = None) -> List[Task]:
        """List tasks with optional filters."""
        tasks = list(self.tasks.values())
        
        if folder_id:
            folder = self.folders.get(folder_id)
            if folder:
                tasks = [t for t in tasks if t.id in folder.task_ids]
            else:
                return []
        
        if status:
            tasks = [t for t in tasks if t.status == status]
        
        if priority:
            tasks = [t for t in tasks if t.priority == priority]
        
        if tag:
            tasks = [t for t in tasks if tag in t.tags]
        
        return tasks

    def update_task(self, task_id: str, title: Optional[str] = None,
                    description: Optional[str] = None, status: Optional[str] = None,
                    priority: Optional[str] = None, due_date: Optional[datetime] = None,
                    tags: Optional[List[str]] = None) -> Task:
        """Update a task's properties."""
        if task_id not in self.tasks:
            raise ValueError(f"Task '{task_id}' not found")
        
        task = self.tasks[task_id]
        
        if title is not None:
            task.title = title
        if description is not None:
            task.description = description
        if status is not None:
            task.status = status
        if priority is not None:
            task.priority = priority
        if due_date is not None:
            task.due_date = due_date.isoformat()
        if tags is not None:
            task.tags = tags
        
        task.updated_at = datetime.now().isoformat()
        self.save_data()
        print(f"🔄 Updated task: {task.title}")
        return task

    def delete_task(self, task_id: str) -> None:
        """Delete a task."""
        if task_id not in self.tasks:
            raise ValueError(f"Task '{task_id}' not found")
        
        task = self.tasks[task_id]
        
        # Remove task from all folders
        for folder in self.folders.values():
            if task_id in folder.task_ids:
                folder.task_ids.remove(task_id)
        
        del self.tasks[task_id]
        self.save_data()
        print(f"🗑️ Deleted task: {task.title}")

    def move_task_to_folder(self, task_id: str, folder_id: str) -> None:
        """Move a task to a different folder."""
        if task_id not in self.tasks:
            raise ValueError(f"Task '{task_id}' not found")
        if folder_id not in self.folders:
            raise ValueError(f"Folder '{folder_id}' not found")
        
        # Remove from current folder
        for folder in self.folders.values():
            if task_id in folder.task_ids:
                folder.task_ids.remove(task_id)
        
        # Add to new folder
        self.folders[folder_id].task_ids.append(task_id)
        self.save_data()
        print(f"📦 Moved task '{self.tasks[task_id].title}' to folder '{self.folders[folder_id].name}'")

    # ==================== Time Entry Operations ====================

    def add_time_entry(self, task_id: str, start_time: datetime, end_time: datetime,
                       description: str = "") -> TimeEntry:
        """Add a time entry to a task."""
        if task_id not in self.tasks:
            raise ValueError(f"Task '{task_id}' not found")
        
        if start_time >= end_time:
            raise ValueError("Start time must be before end time")
        
        task = self.tasks[task_id]
        entry = task.add_time_entry(start_time, end_time, description)
        
        # Auto-update status if time is being tracked
        if task.status == "pending":
            task.status = "in_progress"
        
        self.save_data()
        print(f"⏱️ Added time entry to '{task.title}': {entry.duration_minutes:.2f} minutes")
        return entry

    def add_time_entry_now(self, task_id: str, duration_minutes: float,
                           description: str = "") -> TimeEntry:
        """Add a time entry for the current time with specified duration."""
        end_time = datetime.now()
        start_time = end_time - timedelta(minutes=duration_minutes)
        return self.add_time_entry(task_id, start_time, end_time, description)

    def get_task_time_entries(self, task_id: str) -> List[TimeEntry]:
        """Get all time entries for a task."""
        if task_id not in self.tasks:
            raise ValueError(f"Task '{task_id}' not found")
        return self.tasks[task_id].time_entries

    def get_total_time(self, task_id: str) -> float:
        """Get total time spent on a task in minutes."""
        if task_id not in self.tasks:
            raise ValueError(f"Task '{task_id}' not found")
        return self.tasks[task_id].get_total_time()

    # ==================== Date Range Reports ====================

    def get_tasks_by_date_range(self, start_date: datetime, end_date: datetime) -> List[Task]:
        """Get tasks created or updated within a date range."""
        results = []
        for task in self.tasks.values():
            task_created = datetime.fromisoformat(task.created_at)
            task_updated = datetime.fromisoformat(task.updated_at)
            
            # Check if task was created or updated within the range
            if (start_date <= task_created <= end_date) or (start_date <= task_updated <= end_date):
                results.append(task)
        return results

    def get_time_entries_by_date_range(self, start_date: datetime, end_date: datetime) -> List[Dict]:
        """Get all time entries within a date range."""
        results = []
        for task in self.tasks.values():
            for entry in task.time_entries:
                entry_date = datetime.fromisoformat(entry.created_at)
                if start_date <= entry_date <= end_date:
                    results.append({
                        'task_id': task.id,
                        'task_title': task.title,
                        'entry': entry,
                        'date': entry_date
                    })
        return sorted(results, key=lambda x: x['date'])

    def get_task_time_by_date_range(self, task_id: str, start_date: datetime, end_date: datetime) -> float:
        """Get total time for a specific task within a date range."""
        if task_id not in self.tasks:
            raise ValueError(f"Task '{task_id}' not found")
        
        task = self.tasks[task_id]
        total_minutes = 0
        for entry in task.time_entries:
            entry_date = datetime.fromisoformat(entry.created_at)
            if start_date <= entry_date <= end_date:
                total_minutes += entry.duration_minutes
        return round(total_minutes / 60, 2)  # Return in hours

    def get_folder_time_by_date_range(self, folder_id: str, start_date: datetime, end_date: datetime) -> float:
        """Get total time for all tasks in a folder within a date range."""
        if folder_id not in self.folders:
            raise ValueError(f"Folder '{folder_id}' not found")
        
        folder = self.folders[folder_id]
        total_hours = 0
        for task_id in folder.task_ids:
            if task_id in self.tasks:
                total_hours += self.get_task_time_by_date_range(task_id, start_date, end_date)
        return round(total_hours, 2)

    def get_activity_summary_by_date_range(self, start_date: datetime, end_date: datetime) -> Dict:
        """Get a summary of activity within a date range."""
        time_entries = self.get_time_entries_by_date_range(start_date, end_date)
        
        # Group by task
        task_summary = {}
        for item in time_entries:
            task_id = item['task_id']
            task_title = item['task_title']
            duration = item['entry'].duration_minutes
            
            if task_id not in task_summary:
                task_summary[task_id] = {
                    'title': task_title,
                    'total_minutes': 0,
                    'entries': []
                }
            task_summary[task_id]['total_minutes'] += duration
            task_summary[task_id]['entries'].append({
                'date': item['date'].strftime('%Y-%m-%d %H:%M'),
                'duration': duration,
                'description': item['entry'].description
            })
        
        # Convert to hours and sort
        for task_id in task_summary:
            task_summary[task_id]['total_hours'] = round(task_summary[task_id]['total_minutes'] / 60, 2)
        
        return {
            'start_date': start_date.strftime('%Y-%m-%d'),
            'end_date': end_date.strftime('%Y-%m-%d'),
            'total_entries': len(time_entries),
            'total_hours': round(sum(item['entry'].duration_minutes for item in time_entries) / 60, 2),
            'tasks': task_summary
        }

    # ==================== Reporting ====================

    def get_folder_statistics(self, folder_id: str) -> dict:
        """Get statistics for a folder."""
        if folder_id not in self.folders:
            raise ValueError(f"Folder '{folder_id}' not found")
        
        folder = self.folders[folder_id]
        tasks = [self.tasks[tid] for tid in folder.task_ids if tid in self.tasks]
        
        total_time = sum(t.get_total_time() for t in tasks)
        completed = sum(1 for t in tasks if t.status == "completed")
        
        return {
            'folder_name': folder.name,
            'task_count': len(tasks),
            'completed_tasks': completed,
            'completion_rate': round(completed / len(tasks) * 100, 2) if tasks else 0,
            'total_time_minutes': round(total_time, 2),
            'total_time_hours': round(total_time / 60, 2)
        }

    def search_tasks(self, query: str) -> List[Task]:
        """Search tasks by title, description, or tags."""
        query = query.lower()
        results = []
        for task in self.tasks.values():
            if (query in task.title.lower() or
                query in task.description.lower() or
                any(query in tag.lower() for tag in task.tags)):
                results.append(task)
        return results

    def get_overdue_tasks(self) -> List[Task]:
        """Get all overdue tasks."""
        now = datetime.now()
        overdue = []
        for task in self.tasks.values():
            if task.due_date and task.status != "completed":
                due = datetime.fromisoformat(task.due_date)
                if due < now:
                    overdue.append(task)
        return overdue


def print_task(task: Task, show_time: bool = True) -> None:
    """Pretty print a task."""
    print(f"\n📌 {task.title} (ID: {task.id})")
    print(f"   Status: {task.status} | Priority: {task.priority}")
    if task.description:
        print(f"   Description: {task.description}")
    if task.due_date:
        print(f"   Due: {task.due_date}")
    if task.tags:
        print(f"   Tags: {', '.join(task.tags)}")
    if show_time and task.time_entries:
        total_hours = task.get_total_time_hours()
        print(f"   ⏱️ Total time: {total_hours:.2f} hours ({len(task.time_entries)} entries)")
        for i, entry in enumerate(task.time_entries, 1):
            print(f"      {i}. {entry.duration_minutes:.2f} min - {entry.description or 'No description'}")


def print_folder(folder: Folder, manager: ProjectManager, show_tasks: bool = True) -> None:
    """Pretty print a folder."""
    print(f"\n📁 {folder.name} (ID: {folder.id})")
    if folder.description:
        print(f"   Description: {folder.description}")
    if folder.parent_folder_id:
        parent = manager.get_folder(folder.parent_folder_id)
        if parent:
            print(f"   Parent: {parent.name}")
    
    if show_tasks and folder.task_ids:
        print(f"   Tasks ({len(folder.task_ids)}):")
        for task_id in folder.task_ids:
            task = manager.get_task(task_id)
            if task:
                print(f"      - {task.title} [{task.status}] ({task.get_total_time_hours():.2f}h)")


def main():
    """Example usage of the Project Management System."""
    print("=" * 60)
    print("🚀 PROJECT MANAGEMENT SYSTEM")
    print("=" * 60)
    
    # Initialize the system
    pm = ProjectManager("project_data.json")
    
    # ========== CREATE FOLDERS ==========
    print("\n📁 Creating folders...")
    dev_folder = pm.create_folder("Development", "Software development projects")
    design_folder = pm.create_folder("Design", "Design and UX projects")
    research_folder = pm.create_folder("Research", "Research and learning tasks", dev_folder.id)
    
    # ========== CREATE TASKS ==========
    print("\n📌 Creating tasks...")
    
    # Task 1: Development task with time entries
    task1 = pm.create_task(
        title="Implement Authentication",
        description="Add JWT authentication to the API",
        priority="high",
        due_date=datetime.now() + timedelta(days=3),
        folder_id=dev_folder.id,
        tags=["backend", "security"]
    )
    
    # Task 2: Design task
    task2 = pm.create_task(
        title="Create Wireframes",
        description="Design wireframes for the new dashboard",
        priority="medium",
        due_date=datetime.now() + timedelta(days=5),
        folder_id=design_folder.id,
        tags=["ux", "design"]
    )
    
    # Task 3: Research task (subfolder)
    task3 = pm.create_task(
        title="Research ML Libraries",
        description="Evaluate TensorFlow vs PyTorch for the project",
        priority="low",
        due_date=datetime.now() + timedelta(days=7),
        folder_id=research_folder.id,
        tags=["ml", "research"]
    )
    
    # Task 4: Another development task
    task4 = pm.create_task(
        title="Write Documentation",
        description="Document the API endpoints",
        priority="medium",
        folder_id=dev_folder.id,
        tags=["documentation"]
    )
    
    # ========== ADD TIME ENTRIES ==========
    print("\n⏱️ Adding time entries...")
    
    # Add time to task1 (Authentication)
    now = datetime.now()
    pm.add_time_entry(task1.id, now - timedelta(hours=2), now - timedelta(hours=1), "Initial setup")
    pm.add_time_entry(task1.id, now - timedelta(minutes=90), now - timedelta(minutes=30), "JWT implementation")
    pm.add_time_entry_now(task1.id, 45, "Testing authentication")
    
    # Add time to task2 (Wireframes)
    pm.add_time_entry(task2.id, now - timedelta(hours=1), now, "Low-fidelity wireframes")
    pm.add_time_entry_now(task2.id, 30, "Feedback review")
    
    # Add time to task3 (Research)
    pm.add_time_entry(task3.id, now - timedelta(hours=3), now - timedelta(hours=1), "TensorFlow research")
    pm.add_time_entry_now(task3.id, 60, "PyTorch comparison")
    
    # ========== UPDATE TASK STATUS ==========
    print("\n🔄 Updating tasks...")
    pm.update_task(task1.id, status="in_progress")
    pm.update_task(task2.id, status="completed")
    pm.update_task(task3.id, status="in_progress", priority="medium")
    
    # ========== DISPLAY INFORMATION ==========
    print("\n" + "=" * 60)
    print("📊 PROJECT OVERVIEW")
    print("=" * 60)
    
    # Display all folders
    print("\n📁 All Folders:")
    for folder in pm.list_folders():
        print_folder(folder, pm, show_tasks=True)
    
    # Display tasks by folder
    print("\n📌 All Tasks by Folder:")
    
    print(f"\n  📁 {dev_folder.name}:")
    for task in pm.list_tasks(folder_id=dev_folder.id):
        print(f"    {task.title} [{task.status}] - {task.get_total_time_hours():.2f}h")
    
    print(f"\n  📁 {design_folder.name}:")
    for task in pm.list_tasks(folder_id=design_folder.id):
        print(f"    {task.title} [{task.status}] - {task.get_total_time_hours():.2f}h")
    
    print(f"\n  📁 {research_folder.name}:")
    for task in pm.list_tasks(folder_id=research_folder.id):
        print(f"    {task.title} [{task.status}] - {task.get_total_time_hours():.2f}h")
    
    # ========== STATISTICS ==========
    print("\n📊 Folder Statistics:")
    for folder in pm.list_folders():
        stats = pm.get_folder_statistics(folder.id)
        print(f"  📁 {stats['folder_name']}:")
        print(f"    Tasks: {stats['task_count']} | Completed: {stats['completed_tasks']}")
        print(f"    Completion Rate: {stats['completion_rate']}%")
        print(f"    Total Time: {stats['total_time_hours']:.2f} hours")
    
    # ========== SEARCH ==========
    print("\n🔍 Searching for 'authentication':")
    results = pm.search_tasks("authentication")
    for task in results:
        print(f"  - {task.title} ({task.status})")
    
    # ========== TIME ENTRIES DETAIL ==========
    print("\n⏱️ Detailed Time Entries for Authentication Task:")
    task = pm.get_task(task1.id)
    print_task(task, show_time=True)
    
    # ========== DEMO COMPLETE ==========
    print("\n" + "=" * 60)
    print("✅ Demo Complete! Data saved to project_data.json")
    print("=" * 60)
    
    print("\n💡 Try these commands in the Python shell:")
    print("  from project_manager import ProjectManager")
    print("  pm = ProjectManager()")
    print("  pm.create_task('New Task', 'Description')")
    print("  pm.list_tasks()")
    print("  pm.add_time_entry_now(task_id, 30, 'Worked on task')")


if __name__ == "__main__":
    main()