# 📋 Project Management System

A comprehensive project management application built with Flask that allows you to manage tasks, folders, time tracking, and generate detailed reports with Philippine Timezone support.

## ✨ Features

### 📊 Dashboard

- Real-time statistics overview
- Task status distribution
- Priority breakdown
- Recent tasks quick view
- Active timer count

### 📌 Task Management

- Create, edit, and delete tasks
- Set priorities: Low, Medium, High
- Track task status: Pending, In Progress, Completed, Archived
- Add due dates and tags
- Filter and search tasks
- Bulk delete completed tasks

### 📁 Folder Organization

- Create and manage folders
- Nested folder structure
- Move tasks between folders
- Folder statistics

### ⏱️ Time Tracking

- Start and stop timers for tasks
- Manual time entry
- Real-time timer display
- Multiple simultaneous timers
- Philippine Timezone support (PHT/UTC+8)
- Automatic status updates

### 📈 Reports & Analytics

- Overall project statistics
- Status and priority breakdowns
- Date range reports
- Folder performance metrics
- Overdue task tracking
- Completed tasks report with bullet format
- Time analysis by task and folder

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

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

Your app will be live at:

[https://your-app-name.onrender.com](https://your-app-name.onrender.com)

### Deploy to Heroku

1. Install Heroku CLI
2. Create a `Procfile`:

   ```text
   web: gunicorn app:app
   ```

3. Deploy:

   ```bash
   heroku create project-management-system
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
├── app.py                    # Main Flask application
├── project_manager.py        # Backend logic
├── requirements.txt          # Python dependencies
├── README.md                 # This file
├── render.yaml               # Render deployment config
├── project_data.json         # Data storage (auto-created)
└── templates/                # HTML templates
    ├── base.html             # Base template
    ├── index.html            # Dashboard
    ├── tasks.html            # Task management
    ├── folders.html          # Folder management
    ├── view_task.html        # Task details
    ├── create_task.html      # Create task form
    ├── edit_task.html        # Edit task form
    ├── delete_task.html      # Delete confirmation
    ├── reports.html          # Reports dashboard
    ├── reports_date_range.html  # Date range reports
    ├── view_folder.html      # Folder details
    ├── create_folder.html    # Create folder form
    ├── active_timers.html    # Active timers page
    ├── completed_tasks_report.html  # Completed tasks report
    └── mysearch.html         # Search results
```

## ⚠️ Known Limitation

Active timers are stored in memory (not in `project_data.json`), so a running
timer is lost if the server restarts. Once a timer is stopped, the resulting
time entry is saved permanently.

## 💻 Usage Guide

### Creating a Task

1. Click **New Task** button
2. Fill in task details
3. Select a folder (optional)
4. Add due date and tags
5. Click **Create Task**

### Tracking Time

1. Open a task
2. Click **Start Timer**
3. Work on the task
4. Click **Stop Timer**
5. Add a description
6. Time is automatically logged

### Running Multiple Timers

1. Open Task A → Click **Start Timer**
2. Open Task B in new tab → Click **Start Timer**
3. Open Task C in new tab → Click **Start Timer**
4. Click **Timers** in navigation to see all running timers
5. Stop individual timers from the Timers page

### Managing Folders

1. Go to **Folders** page
2. Click **New Folder**
3. Enter folder name and description
4. Select parent folder (optional)

### Generating Reports

1. Go to **Reports** page
2. Select **Date Range Report** for custom date filtering
3. Select **Completed Tasks Report** for bullet-format report
4. Choose start and end dates
5. Click **Generate Report**

## 🛠️ Technologies Used

- **Backend:** Python 3.11, Flask 2.3+
- **Frontend:** HTML5, CSS3, JavaScript, Font Awesome Icons
- **Database:** JSON file storage
- **Timezone:** Philippine Time (PHT/UTC+8)
- **Deployment:** Render, Heroku, Azure

## 📊 API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/api/tasks` | `GET` | Get all tasks (JSON) |
| `/api/task/<id>` | `GET` | Get specific task (JSON) |
| `/api/timers/active` | `GET` | Get all active timers |
| `/api/completed-tasks-report` | `GET` | Get completed tasks report (JSON) |
| `/task/<id>/timer/start` | `POST` | Start timer |
| `/task/<id>/timer/stop` | `POST` | Stop timer |
| `/task/<id>/timer/status` | `GET` | Check timer status |
| `/task/<id>/timer/cancel` | `POST` | Cancel timer |

## 🔧 Environment Variables

| Variable | Description | Required |
|---|---|---|
| `SECRET_KEY` | Flask secret key | Yes |
| `PORT` | Port to run on | No (default: 5000) |
| `FLASK_ENV` | Environment (development/production) | No |

## 📝 Data Storage

The application uses JSON file storage by default (`project_data.json`). For production, consider upgrading to:

- **MongoDB:** `pip install pymongo`
- **PostgreSQL:** `pip install psycopg2`
- **SQLite:** Built-in with Python

## 🧪 Testing

```bash
# Run tests (if you have test files)
python -m pytest tests/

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
- [ ] Time tracking visualization
- [ ] File attachments

---

⭐ **Star this repository if you find it helpful!**

Made with ❤️ by [Querubin Zacarias]

---

## Additional Files

### requirements.txt

```text
Flask>=2.3.0
pandas>=2.0.0
plotly>=5.14.0
python-dateutil>=2.8.2
pytz>=2023.3
gunicorn>=20.1.0
```