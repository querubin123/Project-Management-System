import json
import os
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict, field
import hashlib
import pytz


@dataclass
class TimeEntry:
    """Represents a single time entry for a task."""
    id: str
    start_time: str
    end_time: str
    duration_minutes: float
    description: str = ""
    created_at: str = field(default_factory=lambda: datetime.now(pytz.UTC).isoformat())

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
    status: str = "pending"
    priority: str = "medium"
    created_at: str = field(default_factory=lambda: datetime.now(pytz.UTC).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(pytz.UTC).isoformat())
    due_date: Optional[str] = None
    time_entries: List[TimeEntry] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    subtasks: List[str] = field(default_factory=list)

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
        self.updated_at = datetime.now(pytz.UTC).isoformat()
        return entry

    def get_total_time(self) -> float:
        """Get total time spent on this task in minutes."""
        return sum(entry.duration_minutes for entry in self.time_entries)

    def get_total_time_hours(self) -> float:
        """Get total time spent on this task in hours."""
        return round(self.get_total_time() / 60.0, 2)

    def add_subtask(self, title: str) -> dict:
        subtask = {
            'id': str(uuid.uuid4())[:8],
            'title': title,
            'done': False,
            'created_at': datetime.now(pytz.UTC).isoformat()
        }
        self.subtasks.append(subtask)
        self.updated_at = datetime.now(pytz.UTC).isoformat()
        return subtask

    def toggle_subtask(self, subtask_id: str) -> Optional[dict]:
        for st in self.subtasks:
            if st.get('id') == subtask_id:
                st['done'] = not st.get('done', False)
                self.updated_at = datetime.now(pytz.UTC).isoformat()
                return st
        return None

    def delete_subtask(self, subtask_id: str) -> bool:
        before = len(self.subtasks)
        self.subtasks = [st for st in self.subtasks if st.get('id') != subtask_id]
        if len(self.subtasks) != before:
            self.updated_at = datetime.now(pytz.UTC).isoformat()
            return True
        return False

    def get_subtask_progress(self) -> dict:
        total = len(self.subtasks)
        done = sum(1 for st in self.subtasks if st.get('done'))
        pct = round(done / total * 100) if total else 0
        return {'total': total, 'done': done, 'percent': pct}

    def to_dict(self) -> dict:
        data = asdict(self)
        data['time_entries'] = [entry.to_dict() for entry in self.time_entries]
        return data

    @classmethod
    def from_dict(cls, data: dict) -> 'Task':
        time_entries = [TimeEntry.from_dict(te) for te in data.get('time_entries', [])]
        data = {k: v for k, v in data.items() if k != 'time_entries'}
        # Migrate legacy string-only subtasks to structured dicts
        raw_subtasks = data.get('subtasks', [])
        migrated = []
        for st in raw_subtasks:
            if isinstance(st, str):
                migrated.append({'id': str(uuid.uuid4())[:8], 'title': st, 'done': False,
                                  'created_at': datetime.now(pytz.UTC).isoformat()})
            else:
                migrated.append(st)
        data['subtasks'] = migrated
        task = cls(**data)
        task.time_entries = time_entries
        return task


@dataclass
class Folder:
    """Represents a folder containing tasks."""
    id: str
    name: str
    description: str = ""
    created_at: str = field(default_factory=lambda: datetime.now(pytz.UTC).isoformat())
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
        self.active_timers: Dict[str, dict] = {}
        self.load_data()

    def load_data(self) -> None:
        """Load data from JSON file."""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r') as f:
                    data = json.load(f)
                
                self.tasks = {}
                for task_id, task_data in data.get('tasks', {}).items():
                    self.tasks[task_id] = Task.from_dict(task_data)
                
                self.folders = {}
                for folder_id, folder_data in data.get('folders', {}).items():
                    self.folders[folder_id] = Folder.from_dict(folder_data)

                # Restore active timers, but drop any pointing at tasks that no longer exist
                self.active_timers = {
                    tid: t for tid, t in data.get('active_timers', {}).items() if tid in self.tasks
                }

                print(f"✅ Loaded {len(self.tasks)} tasks and {len(self.folders)} folders from {self.data_file}")
            except Exception as e:
                print(f"⚠️ Error loading data: {e}")
                self.tasks = {}
                self.folders = {}
                self.active_timers = {}

    def save_data(self) -> None:
        """Save data to JSON file."""
        data = {
            'tasks': {task_id: task.to_dict() for task_id, task in self.tasks.items()},
            'folders': {folder_id: folder.to_dict() for folder_id, folder in self.folders.items()},
            'active_timers': self.active_timers
        }
        with open(self.data_file, 'w') as f:
            json.dump(data, f, indent=2)
        print(f"💾 Data saved to {self.data_file}")

    # ==================== Folder Operations ====================

    def create_folder(self, name: str, description: str = "", parent_folder_id: Optional[str] = None) -> Folder:
        if parent_folder_id and parent_folder_id not in self.folders:
            raise ValueError(f"Parent folder '{parent_folder_id}' not found")
        
        folder = Folder.create(name, description, parent_folder_id)
        self.folders[folder.id] = folder
        self.save_data()
        print(f"📁 Created folder: {name} (ID: {folder.id})")
        return folder

    def get_folder(self, folder_id: str) -> Optional[Folder]:
        return self.folders.get(folder_id)

    def get_folder_by_name(self, name: str) -> Optional[Folder]:
        for folder in self.folders.values():
            if folder.name.lower() == name.lower():
                return folder
        return None

    def list_folders(self) -> List[Folder]:
        return list(self.folders.values())

    def delete_folder(self, folder_id: str, move_tasks: bool = True) -> None:
        if folder_id not in self.folders:
            raise ValueError(f"Folder '{folder_id}' not found")
        
        folder = self.folders[folder_id]
        if move_tasks and folder.parent_folder_id:
            parent = self.folders.get(folder.parent_folder_id)
            if parent:
                parent.task_ids.extend(folder.task_ids)
        
        del self.folders[folder_id]
        self.save_data()

    # ==================== Task Operations ====================

    def create_task(self, title: str, description: str = "", priority: str = "medium",
                    due_date: Optional[datetime] = None, folder_id: Optional[str] = None,
                    tags: List[str] = None) -> Task:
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
        return self.tasks.get(task_id)

    def get_task_by_title(self, title: str) -> Optional[Task]:
        for task in self.tasks.values():
            if task.title.lower() == title.lower():
                return task
        return None

    def list_tasks(self, folder_id: Optional[str] = None, status: Optional[str] = None,
                   priority: Optional[str] = None, tag: Optional[str] = None) -> List[Task]:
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
        
        task.updated_at = datetime.now(pytz.UTC).isoformat()
        self.save_data()
        return task

    def delete_task(self, task_id: str) -> None:
        if task_id not in self.tasks:
            raise ValueError(f"Task '{task_id}' not found")
        
        task = self.tasks[task_id]
        for folder in self.folders.values():
            if task_id in folder.task_ids:
                folder.task_ids.remove(task_id)
        
        del self.tasks[task_id]
        self.save_data()

    def move_task_to_folder(self, task_id: str, folder_id: str) -> None:
        if task_id not in self.tasks:
            raise ValueError(f"Task '{task_id}' not found")
        if folder_id not in self.folders:
            raise ValueError(f"Folder '{folder_id}' not found")
        
        for folder in self.folders.values():
            if task_id in folder.task_ids:
                folder.task_ids.remove(task_id)
        
        self.folders[folder_id].task_ids.append(task_id)
        self.save_data()

    # ==================== Subtask Operations ====================

    def add_subtask(self, task_id: str, title: str) -> dict:
        if task_id not in self.tasks:
            raise ValueError(f"Task '{task_id}' not found")
        subtask = self.tasks[task_id].add_subtask(title)
        self.save_data()
        return subtask

    def toggle_subtask(self, task_id: str, subtask_id: str) -> Optional[dict]:
        if task_id not in self.tasks:
            raise ValueError(f"Task '{task_id}' not found")
        result = self.tasks[task_id].toggle_subtask(subtask_id)
        self.save_data()
        return result

    def delete_subtask(self, task_id: str, subtask_id: str) -> bool:
        if task_id not in self.tasks:
            raise ValueError(f"Task '{task_id}' not found")
        result = self.tasks[task_id].delete_subtask(subtask_id)
        self.save_data()
        return result

    # ==================== Timer Operations ====================

    def start_timer(self, task_id: str, start_time_iso: str, task_title: str) -> dict:
        self.active_timers[task_id] = {
            'start_time': start_time_iso,
            'task_id': task_id,
            'task_title': task_title
        }
        self.save_data()
        return self.active_timers[task_id]

    def cancel_timer(self, task_id: str) -> bool:
        if task_id in self.active_timers:
            del self.active_timers[task_id]
            self.save_data()
            return True
        return False

    # ==================== Sorting / Pagination ====================

    @staticmethod
    def sort_tasks(tasks: List[Task], sort_by: str = 'updated_at', order: str = 'desc') -> List[Task]:
        reverse = order != 'asc'

        def key_fn(t: Task):
            if sort_by == 'due_date':
                return t.due_date or ('9999' if reverse else '0000')
            if sort_by == 'priority':
                weight = {'high': 3, 'medium': 2, 'low': 1}
                return weight.get(t.priority, 0)
            if sort_by == 'title':
                return t.title.lower()
            if sort_by == 'total_time':
                return t.get_total_time()
            if sort_by == 'created_at':
                return t.created_at
            return t.updated_at

        try:
            return sorted(tasks, key=key_fn, reverse=reverse)
        except TypeError:
            return tasks

    @staticmethod
    def paginate(items: List[Any], page: int = 1, per_page: int = 10) -> dict:
        total = len(items)
        total_pages = max(1, (total + per_page - 1) // per_page)
        page = max(1, min(page, total_pages))
        start = (page - 1) * per_page
        end = start + per_page
        return {
            'page_items': items[start:end],
            'page': page,
            'per_page': per_page,
            'total': total,
            'total_pages': total_pages,
            'has_prev': page > 1,
            'has_next': page < total_pages
        }

    # ==================== Time Entry Operations ====================

    def add_time_entry(self, task_id: str, start_time: datetime, end_time: datetime,
                       description: str = "") -> TimeEntry:
        if task_id not in self.tasks:
            raise ValueError(f"Task '{task_id}' not found")
        if start_time >= end_time:
            raise ValueError("Start time must be before end time")
        
        task = self.tasks[task_id]
        entry = task.add_time_entry(start_time, end_time, description)
        if task.status == "pending":
            task.status = "in_progress"
        self.save_data()
        return entry

    def add_time_entry_now(self, task_id: str, duration_minutes: float,
                           description: str = "") -> TimeEntry:
        end_time = datetime.now(pytz.UTC)
        start_time = end_time - timedelta(minutes=duration_minutes)
        return self.add_time_entry(task_id, start_time, end_time, description)

    def get_task_time_entries(self, task_id: str) -> List[TimeEntry]:
        if task_id not in self.tasks:
            raise ValueError(f"Task '{task_id}' not found")
        return self.tasks[task_id].time_entries

    def get_total_time(self, task_id: str) -> float:
        if task_id not in self.tasks:
            raise ValueError(f"Task '{task_id}' not found")
        return self.tasks[task_id].get_total_time()

    # ==================== Completed Tasks Report ====================

    def generate_completed_tasks_report(self) -> dict:
        """Generate a detailed report of all completed tasks."""
        completed_tasks = self.list_tasks(status='completed')
        
        if not completed_tasks:
            return {
                'total_completed': 0,
                'total_hours': 0,
                'average_hours': 0,
                'tasks': [],
                'by_folder': {},
                'by_priority': {'high': 0, 'medium': 0, 'low': 0},
                'by_priority_hours': {'high': 0, 'medium': 0, 'low': 0},
                'generated_at': datetime.now(pytz.UTC).isoformat()
            }
        
        tasks_data = []
        total_hours = 0
        folder_stats = {}
        priority_stats = {'high': 0, 'medium': 0, 'low': 0}
        priority_hours = {'high': 0, 'medium': 0, 'low': 0}
        
        for task in completed_tasks:
            task_hours = task.get_total_time_hours()
            total_hours += task_hours
            
            task_info = {
                'id': task.id,
                'title': task.title,
                'description': task.description,
                'priority': task.priority,
                'status': task.status,
                'due_date': task.due_date,
                'created_at': task.created_at,
                'updated_at': task.updated_at,
                'total_hours': task_hours,
                'time_entries_count': len(task.time_entries),
                'tags': task.tags
            }
            tasks_data.append(task_info)
            
            folder_name = "Uncategorized"
            for folder in self.folders.values():
                if task.id in folder.task_ids:
                    folder_name = folder.name
                    break
            task_info['folder'] = folder_name
            
            if folder_name not in folder_stats:
                folder_stats[folder_name] = {'count': 0, 'hours': 0}
            folder_stats[folder_name]['count'] += 1
            folder_stats[folder_name]['hours'] += task_hours
            
            if task.priority in priority_stats:
                priority_stats[task.priority] += 1
                priority_hours[task.priority] += task_hours
        
        tasks_data.sort(key=lambda x: x['total_hours'], reverse=True)
        
        return {
            'total_completed': len(completed_tasks),
            'total_hours': round(total_hours, 2),
            'average_hours': round(total_hours / len(completed_tasks), 2) if completed_tasks else 0,
            'tasks': tasks_data,
            'by_folder': folder_stats,
            'by_priority': priority_stats,
            'by_priority_hours': {k: round(v, 2) for k, v in priority_hours.items()},
            'generated_at': datetime.now(pytz.UTC).isoformat()
        }

    def generate_completed_tasks_report_text(self) -> str:
        """Generate a text report of completed tasks in bullet format."""
        report = self.generate_completed_tasks_report()
        
        if report['total_completed'] == 0:
            return "📊 No completed tasks found."
        
        lines = []
        lines.append("=" * 60)
        lines.append("📊 COMPLETED TASKS REPORT")
        lines.append("=" * 60)
        now_ph = datetime.now(pytz.timezone('Asia/Manila'))
        lines.append(f"Generated: {now_ph.strftime('%B %d, %Y at %I:%M %p')} (PHT)")
        lines.append("")
        
        # Summary
        lines.append("📈 SUMMARY")
        lines.append("-" * 40)
        lines.append(f"• Total Completed Tasks: {report['total_completed']}")
        lines.append(f"• Total Time Logged: {report['total_hours']:.2f} hours")
        lines.append(f"• Average Time per Task: {report['average_hours']:.2f} hours")
        lines.append("")
        
        # Task List
        lines.append("✅ COMPLETED TASKS")
        lines.append("-" * 40)
        for i, task in enumerate(report['tasks'], 1):
            lines.append(f"\n  📂 {task['folder']}")
            lines.append(f"  {i}. {task['title']}")
            lines.append(f"     • Priority: {task['priority']}")
            lines.append(f"     • Time Spent: {task['total_hours']:.2f} hours")
            lines.append(f"     • Time Entries: {task['time_entries_count']}")
            if task['tags']:
                lines.append(f"     • Tags: {', '.join(task['tags'])}")
            if task['description']:
                desc = task['description'][:100]
                lines.append(f"     • Description: {desc}{'...' if len(task['description']) > 100 else ''}")
        lines.append("")
        
        return "\n".join(lines)

    # ==================== Date Range Reports ====================

    def get_tasks_by_date_range(self, start_date: datetime, end_date: datetime) -> List[Task]:
        """Get tasks created or updated within a date range."""
        if start_date.tzinfo is None:
            start_date = pytz.UTC.localize(start_date)
        if end_date.tzinfo is None:
            end_date = pytz.UTC.localize(end_date)
        
        results = []
        for task in self.tasks.values():
            task_created = datetime.fromisoformat(task.created_at)
            task_updated = datetime.fromisoformat(task.updated_at)
            
            if task_created.tzinfo is None:
                task_created = pytz.UTC.localize(task_created)
            if task_updated.tzinfo is None:
                task_updated = pytz.UTC.localize(task_updated)
            
            if (start_date <= task_created <= end_date) or (start_date <= task_updated <= end_date):
                results.append(task)
        return results

    def get_time_entries_by_date_range(self, start_date: datetime, end_date: datetime) -> List[Dict]:
        """Get all time entries within a date range."""
        if start_date.tzinfo is None:
            start_date = pytz.UTC.localize(start_date)
        if end_date.tzinfo is None:
            end_date = pytz.UTC.localize(end_date)
        
        results = []
        for task in self.tasks.values():
            for entry in task.time_entries:
                entry_date = datetime.fromisoformat(entry.created_at)
                if entry_date.tzinfo is None:
                    entry_date = pytz.UTC.localize(entry_date)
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
        
        if start_date.tzinfo is None:
            start_date = pytz.UTC.localize(start_date)
        if end_date.tzinfo is None:
            end_date = pytz.UTC.localize(end_date)
        
        task = self.tasks[task_id]
        total_minutes = 0
        for entry in task.time_entries:
            entry_date = datetime.fromisoformat(entry.created_at)
            if entry_date.tzinfo is None:
                entry_date = pytz.UTC.localize(entry_date)
            if start_date <= entry_date <= end_date:
                total_minutes += entry.duration_minutes
        return round(total_minutes / 60, 2)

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
        query = query.lower()
        results = []
        for task in self.tasks.values():
            if (query in task.title.lower() or
                query in task.description.lower() or
                any(query in tag.lower() for tag in task.tags)):
                results.append(task)
        return results

    def get_weekly_time_trend(self, days: int = 14) -> Dict[str, float]:
        """Get total hours logged per day for the last N days (UTC date keys)."""
        now = datetime.now(pytz.UTC)
        start = now - timedelta(days=days - 1)
        buckets = {}
        for i in range(days):
            d = (start + timedelta(days=i)).strftime('%Y-%m-%d')
            buckets[d] = 0.0

        for task in self.tasks.values():
            for entry in task.time_entries:
                try:
                    entry_date = datetime.fromisoformat(entry.created_at)
                except ValueError:
                    continue
                if entry_date.tzinfo is None:
                    entry_date = pytz.UTC.localize(entry_date)
                key = entry_date.astimezone(pytz.UTC).strftime('%Y-%m-%d')
                if key in buckets:
                    buckets[key] += entry.duration_minutes / 60.0

        return {k: round(v, 2) for k, v in buckets.items()}

    def get_overdue_tasks(self) -> List[Task]:
        """Get all overdue tasks."""
        now = datetime.now(pytz.UTC)
        overdue = []
        for task in self.tasks.values():
            if task.due_date and task.status != "completed":
                due = datetime.fromisoformat(task.due_date)
                if due.tzinfo is None:
                    due = pytz.UTC.localize(due)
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
    
    pm = ProjectManager("project_data.json")
    
    print("\n📁 Creating folders...")
    dev_folder = pm.create_folder("Development", "Software development projects")
    design_folder = pm.create_folder("Design", "Design and UX projects")
    research_folder = pm.create_folder("Research", "Research and learning tasks", dev_folder.id)
    
    print("\n📌 Creating tasks...")
    task1 = pm.create_task(
        title="Implement Authentication",
        description="Add JWT authentication to the API",
        priority="high",
        due_date=datetime.now(pytz.UTC) + timedelta(days=3),
        folder_id=dev_folder.id,
        tags=["backend", "security"]
    )
    
    task2 = pm.create_task(
        title="Create Wireframes",
        description="Design wireframes for the new dashboard",
        priority="medium",
        due_date=datetime.now(pytz.UTC) + timedelta(days=5),
        folder_id=design_folder.id,
        tags=["ux", "design"]
    )
    
    task3 = pm.create_task(
        title="Research ML Libraries",
        description="Evaluate TensorFlow vs PyTorch for the project",
        priority="low",
        due_date=datetime.now(pytz.UTC) + timedelta(days=7),
        folder_id=research_folder.id,
        tags=["ml", "research"]
    )
    
    task4 = pm.create_task(
        title="Write Documentation",
        description="Document the API endpoints",
        priority="medium",
        folder_id=dev_folder.id,
        tags=["documentation"]
    )
    
    print("\n⏱️ Adding time entries...")
    now = datetime.now(pytz.UTC)
    pm.add_time_entry(task1.id, now - timedelta(hours=2), now - timedelta(hours=1), "Initial setup")
    pm.add_time_entry(task1.id, now - timedelta(minutes=90), now - timedelta(minutes=30), "JWT implementation")
    pm.add_time_entry_now(task1.id, 45, "Testing authentication")
    pm.add_time_entry(task2.id, now - timedelta(hours=1), now, "Low-fidelity wireframes")
    pm.add_time_entry_now(task2.id, 30, "Feedback review")
    pm.add_time_entry(task3.id, now - timedelta(hours=3), now - timedelta(hours=1), "TensorFlow research")
    pm.add_time_entry_now(task3.id, 60, "PyTorch comparison")
    
    print("\n🔄 Updating tasks...")
    pm.update_task(task1.id, status="in_progress")
    pm.update_task(task2.id, status="completed")
    pm.update_task(task3.id, status="in_progress", priority="medium")
    
    print("\n" + "=" * 60)
    print("📊 PROJECT OVERVIEW")
    print("=" * 60)
    
    print("\n📁 All Folders:")
    for folder in pm.list_folders():
        print_folder(folder, pm, show_tasks=True)
    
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
    
    print("\n📊 Folder Statistics:")
    for folder in pm.list_folders():
        stats = pm.get_folder_statistics(folder.id)
        print(f"  📁 {stats['folder_name']}:")
        print(f"    Tasks: {stats['task_count']} | Completed: {stats['completed_tasks']}")
        print(f"    Completion Rate: {stats['completion_rate']}%")
        print(f"    Total Time: {stats['total_time_hours']:.2f} hours")
    
    print("\n🔍 Searching for 'authentication':")
    results = pm.search_tasks("authentication")
    for task in results:
        print(f"  - {task.title} ({task.status})")
    
    print("\n⏱️ Detailed Time Entries for Authentication Task:")
    task = pm.get_task(task1.id)
    print_task(task, show_time=True)
    
    # ============ COMPLETED TASKS REPORT ============
    print("\n" + "=" * 60)
    print("📊 COMPLETED TASKS REPORT")
    print("=" * 60)
    print(pm.generate_completed_tasks_report_text())
    
    print("\n" + "=" * 60)
    print("✅ Demo Complete! Data saved to project_data.json")
    print("=" * 60)


if __name__ == "__main__":
    main()