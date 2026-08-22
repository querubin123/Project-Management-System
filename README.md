# 📋 Project Management System

A ClickUp-style project management app built with Flask — tasks, folders, a Kanban board, time tracking, and reports, with a full dark-mode UI and Philippine Timezone support.

## ✨ Features

### 🧭 Navigation

- Collapsible left sidebar (Dashboard, Tasks, Board, Reports, Timers) with a live folder list and per-folder task counts
- Dark mode, persisted across visits
- Global quick search and quick-add ("New Task") in the top bar
- Keyboard shortcuts — press **?** in the app to see the full list (`n` new task, `/` search, `d`/`t`/`b` navigate, `Esc` close)
- Slide-in task detail panel — click any task anywhere (list, board, folder, dashboard, search) to view/edit it without leaving the page

### 📊 Dashboard

- Key stats (total tasks, overdue, active timers, hours tracked) with quick links where something needs attention
- Interactive charts (priority breakdown, hours by folder, 14-day time trend)
- Recent activity feed

### 📌 Task Management

- Create, edit, and delete tasks; priorities (Low/Medium/High) and statuses (Pending/In Progress/Completed/Archived)
- Due dates and comma-separated tags, with tag-based filtering and search
- **Kanban board** with drag-and-drop status changes and a "+ Add task" quick-add per column
- **Inline editing** — change status/priority directly from the task list, no need to open the task
- **Checklists/subtasks** on any task, with a progress bar
- Bulk actions on the task list — select multiple tasks to delete, move to a folder, or change status at once
- Sorting and pagination on the task list

### 📁 Folder Organization

- Create and manage folders (with optional nesting via a parent folder)
- Move tasks between folders, individually or in bulk
- Per-folder statistics

### ⏱️ Time Tracking

- Start/stop/cancel timers per task, with multiple timers running simultaneously
- **Timers persist across server restarts** (stored in `project_data.json`, not just memory)
- Manual time entry
- Philippine Timezone display (PHT/UTC+8) throughout
- Automatic status update (pending → in progress) when time is first logged

### 📈 Reports & Analytics

- Overall stats: status/priority breakdowns, folder performance, overdue tasks
- Date-range reports with per-task and per-folder time breakdowns
- Completed Tasks Report — copy-to-clipboard text preview (one click), plus a downloadable `.txt` and a JSON API version

## 🚀 Quick Start

### Prerequisites

- Python 3.8–3.12 recommended (very new Python versions may lack prebuilt wheels for `pandas`)
- pip

### Installation

1. Clone the repository:

   ```bash
   git clone https://github.com/querubin123/Project-Management-System.git
   cd project-management-system
   ```

2. Create a virtual environment (optional but recommended):

   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   # If `pip` isn't recognized on Windows, use: python -m pip install -r requirements.txt
   ```

4. Run the application:

   ```bash
   python app.py
   ```

5. Open your browser and navigate to:

   ```text
   http://localhost:5000
   ```

## 🚀 Deployment

### Deploy to Render (Recommended)

1. Push your code to GitHub
2. Go to [render.com](https://render.com/)
3. Click **New +** → **Web Service**
4. Connect your GitHub repository
5. Configure:

   | Setting | Value |
   |---|---|
   | Name | `project-management-system` |
   | Environment | `Python 3` |
   | Build Command | `pip install -r requirements.txt` |
   | Start Command | `gunicorn app:app` |
   | Plan | `Free` |

6. Click **Create Web Service**
7. Set the `SECRET_KEY` environment variable to a random string, and `FLASK_ENV=production`

Your app will be live at:

[https://your-app-name.onrender.com](https://your-app-name.onrender.com)

### Deploy to Heroku

1. Install Heroku CLI
2. A `Procfile` is already included (`web: gunicorn app:app`)
3. Deploy:

   ```bash
   heroku create project-management-system
   heroku config:set SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
   git push heroku main
   heroku open
   ```

### Deploy to Azure App Service

```bash
# Install Azure CLI
az webapp up --runtime PYTHON:3.11 --sku B1 --logs
```

## 📁 Project Structure

```text
project-management-system/
├── app.py                        # Main Flask application (routes)
├── project_manager.py            # Backend logic (Task/Folder/TimeEntry models, ProjectManager)
├── requirements.txt               # Python dependencies
├── Procfile                       # gunicorn start command, for Heroku/Render
├── .gitignore
├── README.md                      # This file
├── project_data.json              # Data storage (auto-created; tasks, folders, active timers)
└── templates/
    ├── base.html                  # Sidebar, top bar, dark mode, toasts, confirm modal,
    │                               #   slide-in task panel chrome, keyboard shortcuts — shared
    │                               #   by every page
    ├── index.html                 # Dashboard
    ├── tasks.html                 # Task list (filters, sort, bulk actions, inline edit)
    ├── board.html                 # Kanban board (drag-and-drop, per-column quick-add)
    ├── _task_panel.html           # Fragment rendered into the slide-in task panel
    ├── view_task.html             # Full task detail page
    ├── create_task.html           # Create task form
    ├── edit_task.html             # Edit task form
    ├── delete_task.html           # Delete confirmation page
    ├── folders.html                # Folder list
    ├── create_folder.html         # Create folder form
    ├── view_folder.html           # Folder details
    ├── active_timers.html         # All currently running timers
    ├── reports.html               # Overall reports dashboard
    ├── reports_date_range.html    # Date range reports
    ├── completed_tasks_report.html # Completed tasks report (with copy-to-clipboard)
    └── mysearch.html              # Search results
```

## ⌨️ Keyboard Shortcuts

| Key | Action |
|---|---|
| `n` | Open quick-add (new task) |
| `/` | Focus search |
| `d` | Go to Dashboard |
| `t` | Go to Tasks |
| `b` | Go to Board |
| `Esc` | Close the open panel/dialog/quick-add |
| `?` | Show the shortcuts help dialog |

Shortcuts are disabled while typing in any field, and navigation shortcuts are suppressed while a panel or dialog is open.

## 💻 Usage Guide

### Creating a Task

- **Quick-add**: click "New Task" in the top bar (or a column's "+ Add task" on the Board), type a title, press Enter. Fast, but title-only.
- **Full form**: "More options" next to quick-add, or the Tasks page — lets you set description, priority, folder, due date, and tags.

### Tracking Time

1. Open a task (full page or the slide-in panel)
2. Click **Start Timer**
3. Work on the task
4. Click **Stop Timer**, add a description
5. Time is logged automatically — and the timer survives a server restart if you forget to stop it

### Using the Board

1. Go to **Board** in the sidebar
2. Drag a card between columns to change its status
3. Use each column's "+ Add task" to create a task directly into that status

### Managing Folders

1. Go to **Folders** (or use the sidebar's folder list)
2. Click **New Folder**, enter a name and optional description/parent folder

### Generating Reports

1. Go to **Reports** in the sidebar
2. **Date Range** for custom date filtering, or **Completed Tasks** for the bullet-format report
3. On the Completed Tasks report, use the **Copy** button to copy the whole report to your clipboard in one click

## 🛠️ Technologies Used

- **Backend:** Python 3.11, Flask 2.3+
- **Frontend:** HTML5, CSS3 (custom, with light/dark theming via CSS variables), vanilla JavaScript, Plotly.js (dashboard charts), Font Awesome Icons
- **Database:** JSON file storage
- **Timezone:** Philippine Time (PHT/UTC+8)
- **Deployment:** Render, Heroku, Azure

## 📊 API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/api/tasks` | `GET` | Get all tasks (JSON) |
| `/api/task/<id>` | `GET` | Get a specific task (JSON) |
| `/api/task/quick-add` | `POST` | Create a task from just a title (`title`, optional `status`/`folder_id`) |
| `/task/<id>/field` | `POST` | Quick-update a single field (`field=status\|priority`, `value=...`) — used by the board, inline edit, and panel |
| `/task/<id>/panel` | `GET` | HTML fragment for the slide-in task panel |
| `/task/<id>/subtask/add` | `POST` | Add a checklist item |
| `/task/<id>/subtask/<sub_id>/toggle` | `POST` | Toggle a checklist item done/not done |
| `/task/<id>/subtask/<sub_id>/delete` | `POST` | Delete a checklist item |
| `/tasks/bulk-action` | `POST` | Bulk delete/move/status-change (`task_ids[]`, `action`, optional `folder_id`) |
| `/api/timers/active` | `GET` | Get all active timers |
| `/task/<id>/timer/start` | `POST` | Start timer |
| `/task/<id>/timer/stop` | `POST` | Stop timer |
| `/task/<id>/timer/status` | `GET` | Check timer status |
| `/task/<id>/timer/cancel` | `POST` | Cancel timer |
| `/api/dashboard-chart-data` | `GET` | Aggregated data for the dashboard charts |
| `/api/completed-tasks-report` | `GET` | Completed tasks report (JSON) |

## 🔧 Environment Variables

| Variable | Description | Required |
|---|---|---|
| `SECRET_KEY` | Flask secret key | Recommended in production (falls back to a dev default otherwise) |
| `PORT` | Port to run on | No (default: 5000) |
| `FLASK_ENV` | Set to `production` to disable debug mode | No |

## 📝 Data Storage

The application uses JSON file storage (`project_data.json`) — tasks, folders, and **active timers** all live there, so nothing is lost on a restart. For production at scale, consider upgrading to:

- **SQLite:** built into Python, easiest incremental upgrade
- **PostgreSQL:** `pip install psycopg2`
- **MongoDB:** `pip install pymongo`

Note: on some free-tier hosts (e.g. Render's free plan) the filesystem is ephemeral, meaning `project_data.json` can be wiped on redeploy — export/back up your data if that matters to you.

## 🧪 Testing

```bash
# Check code style
flake8 app.py project_manager.py
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Commit changes: `git commit -m 'Add feature'`
4. Push: `git push origin feature-name`
5. Create a Pull Request

## 📄 License

This project is licensed under the MIT License

## 👨‍💻 Author

**Querubin Zacarias**

- GitHub: [@querubin123](https://github.com/querubin123)
- LinkedIn: [Querubin Zacarias](https://www.linkedin.com/in/querubin-zacarias/)

## 🙏 Acknowledgments

- Flask framework
- Render for free hosting
- All contributors and users

## 🗺️ Roadmap

- [ ] User authentication
- [ ] Team collaboration features
- [ ] Email notifications
- [ ] Export reports (PDF/Excel)
- [ ] Mobile app (React Native)
- [ ] Integration with calendars
- [ ] Recurring tasks
- [ ] File attachments
- [ ] Tag support in quick-add (currently full-form only)

---

⭐ **Star this repository if you find it helpful!**

Made with ❤️ by Querubin Zacarias