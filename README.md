# 📋 Project Management System

A comprehensive project management application built with Flask that allows you to manage tasks, folders, time tracking, and generate detailed reports.

## ✨ Features

### 📊 Dashboard

- Real-time statistics overview
- Task status distribution
- Priority breakdown
- Recent tasks quick view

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
- Automatic status updates

### 📈 Reports & Analytics

- Overall project statistics
- Status and priority breakdowns
- Date range reports
- Folder performance metrics
- Overdue task tracking

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- pip, the Python package manager

### Installation

1. Clone the repository:

   ```bash
   git clone https://github.com/your-username/project-management-system.git
   cd project-management-system
   ```

2. Create a virtual environment. This step is optional but recommended:

   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\\Scripts\\activate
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

   [http://localhost:5000](http://localhost:5000)

## 🚀 Deployment

### Deploy to Render (Recommended)

1. Push your code to GitHub.
2. Go to [Render](https://render.com).
3. Click **New +** → **Web Service**.
4. Connect your GitHub repository.
5. Configure the service as follows:

   | Setting | Value |
   |---|---|
   | Name | `project-management-system` |
   | Environment | `Python 3` |
   | Build Command | `pip install -r requirements.txt` |
   | Start Command | `gunicorn app:app` |
   | Plan | `Free` |

6. Click **Create Web Service**.

Your app will be live at:

[https://your-app-name.onrender.com](https://your-app-name.onrender.com)

### Deploy to Heroku

1. Install the Heroku CLI.
2. Create a `Procfile`:

   ```text
   web: gunicorn app:app
   ```

3. Deploy the application:

   ```bash
   heroku create project-management-system
   git push heroku main
   heroku open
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
    ├── base.html
    ├── index.html
    ├── tasks.html
    ├── folders.html
    ├── view_task.html
    ├── create_task.html
    ├── edit_task.html
    ├── delete_task.html
    ├── reports.html
    ├── reports_date_range.html
    ├── view_folder.html
    ├── create_folder.html
    └── search.html
```

## 💻 Usage Guide

### Creating a Task

1. Click the **New Task** button.
2. Fill in the task details.
3. Select a folder, if applicable.
4. Add a due date and tags.
5. Click **Create Task**.

### Tracking Time

1. Open a task.
2. Click **Start Timer**.
3. Work on the task.
4. Click **Stop Timer**.
5. Add a description.
6. Time is logged automatically.

### Managing Folders

1. Go to the **Folders** page.
2. Click **New Folder**.
3. Enter the folder name and description.
4. Select a parent folder, if applicable.

### Generating Reports

1. Go to the **Reports** page.
2. Select **Date Range Report**.
3. Choose the start and end dates.
4. Click **Generate Report**.

## 🛠️ Technologies Used

- **Backend:** Python 3.11, Flask 2.3+
- **Frontend:** HTML5, CSS3, JavaScript
- **Database:** JSON file storage
- **Deployment:** Render, Heroku, Azure

## 📊 API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/api/tasks` | `GET` | Get all tasks as JSON |
| `/api/task/<id>` | `GET` | Get a specific task as JSON |
| `/task/<id>/timer/start` | `POST` | Start the timer for a task |
| `/task/<id>/timer/stop` | `POST` | Stop the timer for a task |
| `/task/<id>/timer/status` | `GET` | Check the timer status |

## 🔧 Environment Variables

| Variable | Description | Required |
|---|---|---|
| `SECRET_KEY` | Flask secret key | Yes |
| `PORT` | Port on which the application runs | No, defaults to `5000` |
| `FLASK_ENV` | Flask environment | No |

## 📝 Data Storage

The application uses JSON file storage by default through `project_data.json`. For production deployments, consider upgrading to one of the following database options:

- MongoDB: `pip install pymongo`
- PostgreSQL: `pip install psycopg2`
- SQLite: Built into Python

## 🤝 Contributing

1. Fork the repository.
2. Create a feature branch:

   ```bash
   git checkout -b feature-name
   ```

3. Commit your changes:

   ```bash
   git commit -m "Add feature"
   ```

4. Push the branch:

   ```bash
   git push origin feature-name
   ```

5. Create a pull request.

## 📄 License

This project is licensed under the MIT License.
