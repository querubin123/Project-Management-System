from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, Response
from datetime import datetime, timedelta
import json
import os
import pytz
from project_manager import ProjectManager, Task, Folder, TimeEntry, print_task

app = Flask(__name__)
app.secret_key = 'your-secret-key-here-change-in-production'

# Define Philippine Timezone (UTC+8)
PH_TIMEZONE = pytz.timezone('Asia/Manila')

# Use a persistent storage path
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'project_data.json')

# Initialize the project manager with the data file
pm = ProjectManager(DATA_FILE)

# Store active timers in memory (supports multiple simultaneous timers)
active_timers = {}


# ============ TIMEZONE HELPERS ============

def get_ph_time():
    """Get current time in Philippine Timezone (PHT/UTC+8)."""
    return datetime.now(PH_TIMEZONE)

def get_ph_time_str():
    """Get current time in Philippine Timezone as string."""
    return get_ph_time().isoformat()

def convert_to_ph_time(dt):
    """Convert any datetime to Philippine Timezone."""
    if dt.tzinfo is None:
        dt = pytz.UTC.localize(dt)
    return dt.astimezone(PH_TIMEZONE)


# ============ CUSTOM FILTERS ============

@app.template_filter('ph_time')
def philippine_time(timestamp_str):
    """Convert UTC timestamp to Philippine Time (UTC+8) - Time only."""
    if not timestamp_str:
        return "N/A"
    
    try:
        if 'T' in timestamp_str:
            if '.' in timestamp_str:
                timestamp_str = timestamp_str.split('.')[0]
            if '+' in timestamp_str:
                timestamp_str = timestamp_str.split('+')[0]
            
            dt = datetime.fromisoformat(timestamp_str)
            
            if dt.tzinfo is None:
                dt = pytz.UTC.localize(dt)
            
            ph_time = dt.astimezone(PH_TIMEZONE)
            return ph_time.strftime('%I:%M %p')
        return timestamp_str
    except Exception as e:
        return timestamp_str


@app.template_filter('ph_date')
def philippine_date(timestamp_str):
    """Get Philippine date only."""
    if not timestamp_str:
        return "N/A"
    
    try:
        if 'T' in timestamp_str:
            if '.' in timestamp_str:
                timestamp_str = timestamp_str.split('.')[0]
            dt = datetime.fromisoformat(timestamp_str)
            
            if dt.tzinfo is None:
                dt = pytz.UTC.localize(dt)
            
            ph_time = dt.astimezone(PH_TIMEZONE)
            return ph_time.strftime('%B %d, %Y')
        return timestamp_str
    except:
        return timestamp_str


@app.template_filter('ph_datetime')
def philippine_datetime(timestamp_str):
    """Get Philippine date and time with full format."""
    if not timestamp_str:
        return "N/A"
    
    try:
        if 'T' in timestamp_str:
            if '.' in timestamp_str:
                timestamp_str = timestamp_str.split('.')[0]
            if '+' in timestamp_str:
                timestamp_str = timestamp_str.split('+')[0]
            
            dt = datetime.fromisoformat(timestamp_str)
            
            if dt.tzinfo is None:
                dt = pytz.UTC.localize(dt)
            
            ph_time = dt.astimezone(PH_TIMEZONE)
            return ph_time.strftime('%B %d, %Y at %I:%M %p')
        return timestamp_str
    except Exception as e:
        return timestamp_str


def format_elapsed_time(seconds):
    """Format elapsed time in a human-readable format."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    
    if hours > 0:
        return f"{hours}h {minutes}m {secs}s"
    elif minutes > 0:
        return f"{minutes}m {secs}s"
    else:
        return f"{secs}s"


# ============ TIMER ROUTES ============

@app.route('/task/<task_id>/timer/start', methods=['POST'])
def start_timer(task_id):
    """Start a timer for a task."""
    task = pm.get_task(task_id)
    if not task:
        return jsonify({'error': 'Task not found'}), 404
    
    if task_id in active_timers:
        return jsonify({'error': 'Timer already running for this task'}), 400
    
    now = get_ph_time()
    
    active_timers[task_id] = {
        'start_time': now.isoformat(),
        'task_id': task_id,
        'task_title': task.title
    }
    
    return jsonify({
        'success': True,
        'message': f'Timer started for "{task.title}"',
        'start_time': active_timers[task_id]['start_time']
    })


@app.route('/task/<task_id>/timer/stop', methods=['POST'])
def stop_timer(task_id):
    """Stop the timer and create a time entry."""
    task = pm.get_task(task_id)
    if not task:
        return jsonify({'error': 'Task not found'}), 404
    
    if task_id not in active_timers:
        return jsonify({'error': 'No active timer for this task'}), 400
    
    timer_data = active_timers[task_id]
    start_time = datetime.fromisoformat(timer_data['start_time'])
    
    if start_time.tzinfo is None:
        start_time = pytz.UTC.localize(start_time)
    
    end_time = get_ph_time()
    
    duration = (end_time - start_time).total_seconds() / 60
    
    description = request.form.get('description', '').strip()
    if not description:
        description = f"Worked on {task.title}"
    
    try:
        start_utc = start_time.astimezone(pytz.UTC)
        end_utc = end_time.astimezone(pytz.UTC)
        
        entry = pm.add_time_entry(task_id, start_utc, end_utc, description)
        del active_timers[task_id]
        
        return jsonify({
            'success': True,
            'message': f'Timer stopped for "{task.title}"',
            'duration_minutes': round(duration, 2),
            'entry': entry.to_dict()
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/task/<task_id>/timer/status', methods=['GET'])
def timer_status(task_id):
    """Check if a timer is running for a task."""
    task = pm.get_task(task_id)
    if not task:
        return jsonify({'error': 'Task not found'}), 404
    
    is_running = task_id in active_timers
    response = {
        'is_running': is_running,
        'task_id': task_id,
        'task_title': task.title
    }
    
    if is_running:
        start_time = datetime.fromisoformat(active_timers[task_id]['start_time'])
        if start_time.tzinfo is None:
            start_time = pytz.UTC.localize(start_time)
        
        now = get_ph_time()
        elapsed = (now - start_time).total_seconds()
        response['start_time'] = active_timers[task_id]['start_time']
        response['elapsed_seconds'] = round(elapsed)
        response['elapsed_formatted'] = format_elapsed_time(elapsed)
    
    return jsonify(response)


@app.route('/task/<task_id>/timer/cancel', methods=['POST'])
def cancel_timer(task_id):
    """Cancel the running timer without saving."""
    if task_id in active_timers:
        del active_timers[task_id]
        return jsonify({'success': True, 'message': 'Timer cancelled'})
    return jsonify({'error': 'No active timer found'}), 400


@app.route('/timers/active')
def active_timers_view():
    """View all currently running timers."""
    if not active_timers:
        return render_template('active_timers.html', timers=[])
    
    timer_data = []
    now = get_ph_time()
    
    for task_id, timer in active_timers.items():
        task = pm.get_task(task_id)
        if task:
            start_time = datetime.fromisoformat(timer['start_time'])
            if start_time.tzinfo is None:
                start_time = pytz.UTC.localize(start_time)
            
            elapsed = (now - start_time).total_seconds()
            hours = int(elapsed // 3600)
            minutes = int((elapsed % 3600) // 60)
            seconds = int(elapsed % 60)
            
            timer_data.append({
                'task_id': task_id,
                'task_title': task.title,
                'start_time': start_time.astimezone(PH_TIMEZONE).strftime('%I:%M %p'),
                'elapsed': f"{hours:02d}:{minutes:02d}:{seconds:02d}",
                'elapsed_seconds': elapsed,
                'elapsed_formatted': format_elapsed_time(elapsed)
            })
    
    return render_template('active_timers.html', timers=timer_data)


@app.route('/api/timers/active')
def api_active_timers():
    """API endpoint for all active timers."""
    timer_data = []
    now = get_ph_time()
    
    for task_id, timer in active_timers.items():
        task = pm.get_task(task_id)
        if task:
            start_time = datetime.fromisoformat(timer['start_time'])
            if start_time.tzinfo is None:
                start_time = pytz.UTC.localize(start_time)
            
            elapsed = (now - start_time).total_seconds()
            
            timer_data.append({
                'task_id': task_id,
                'task_title': task.title,
                'start_time': timer['start_time'],
                'elapsed_seconds': round(elapsed)
            })
    
    return jsonify(timer_data)


# ============ MAIN ROUTES ============

@app.route('/')
def index():
    """Dashboard homepage."""
    folders = pm.list_folders()
    all_tasks = pm.list_tasks()
    
    total_tasks = len(all_tasks)
    completed_tasks = len([t for t in all_tasks if t.status == 'completed'])
    in_progress_tasks = len([t for t in all_tasks if t.status == 'in_progress'])
    pending_tasks = len([t for t in all_tasks if t.status == 'pending'])
    overdue_tasks = len(pm.get_overdue_tasks())
    active_timer_count = len(active_timers)
    
    recent_tasks = sorted(all_tasks, key=lambda t: t.updated_at, reverse=True)[:5]
    total_time_hours = sum(t.get_total_time_hours() for t in all_tasks)
    
    return render_template('index.html',
                         folders=folders,
                         total_tasks=total_tasks,
                         completed_tasks=completed_tasks,
                         in_progress_tasks=in_progress_tasks,
                         pending_tasks=pending_tasks,
                         overdue_tasks=overdue_tasks,
                         active_timer_count=active_timer_count,
                         recent_tasks=recent_tasks,
                         total_time_hours=round(total_time_hours, 2))


@app.route('/folders')
def folders():
    """List all folders."""
    all_folders = pm.list_folders()
    return render_template('folders.html', folders=all_folders)


@app.route('/folder/create', methods=['GET', 'POST'])
def create_folder():
    """Create a new folder."""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        parent_id = request.form.get('parent_id')
        
        if not name:
            flash('Folder name is required', 'error')
            return redirect(url_for('create_folder'))
        
        try:
            folder = pm.create_folder(name, description, parent_id if parent_id else None)
            flash(f'Folder "{name}" created successfully!', 'success')
            return redirect(url_for('folders'))
        except Exception as e:
            flash(f'Error creating folder: {str(e)}', 'error')
            return redirect(url_for('create_folder'))
    
    folders_list = pm.list_folders()
    return render_template('create_folder.html', folders=folders_list)


@app.route('/folder/<folder_id>')
def view_folder(folder_id):
    """View a specific folder."""
    folder = pm.get_folder(folder_id)
    if not folder:
        flash('Folder not found', 'error')
        return redirect(url_for('folders'))
    
    tasks = pm.list_tasks(folder_id=folder_id)
    stats = pm.get_folder_statistics(folder_id)
    
    return render_template('view_folder.html', 
                         folder=folder, 
                         tasks=tasks, 
                         stats=stats)


@app.route('/folder/delete/<folder_id>')
def delete_folder(folder_id):
    """Delete a folder."""
    folder = pm.get_folder(folder_id)
    if not folder:
        flash('Folder not found', 'error')
        return redirect(url_for('folders'))
    
    try:
        pm.delete_folder(folder_id, move_tasks=True)
        flash(f'Folder "{folder.name}" deleted successfully!', 'success')
    except Exception as e:
        flash(f'Error deleting folder: {str(e)}', 'error')
    
    return redirect(url_for('folders'))


@app.route('/tasks')
def tasks():
    """List all tasks with filters."""
    status = request.args.get('status')
    priority = request.args.get('priority')
    tag = request.args.get('tag')
    folder_id = request.args.get('folder_id')
    
    filtered_tasks = pm.list_tasks(
        folder_id=folder_id if folder_id else None,
        status=status if status else None,
        priority=priority if priority else None,
        tag=tag if tag else None
    )
    
    folders = pm.list_folders()
    all_tags = set()
    for task in pm.list_tasks():
        all_tags.update(task.tags)
    
    return render_template('tasks.html', 
                         tasks=filtered_tasks,
                         folders=folders,
                         all_tags=sorted(all_tags),
                         current_status=status,
                         current_priority=priority,
                         current_tag=tag,
                         current_folder=folder_id,
                         active_timers=active_timers)


@app.route('/task/create', methods=['GET', 'POST'])
def create_task():
    """Create a new task."""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        priority = request.form.get('priority', 'medium')
        folder_id = request.form.get('folder_id')
        due_date_str = request.form.get('due_date')
        tags_str = request.form.get('tags', '').strip()
        
        if not title:
            flash('Task title is required', 'error')
            return redirect(url_for('create_task'))
        
        tags = [t.strip() for t in tags_str.split(',') if t.strip()]
        due_date = None
        if due_date_str:
            try:
                due_date = datetime.strptime(due_date_str, '%Y-%m-%d')
                if due_date:
                    due_date = PH_TIMEZONE.localize(due_date)
            except ValueError:
                flash('Invalid date format', 'error')
                return redirect(url_for('create_task'))
        
        try:
            task = pm.create_task(
                title=title,
                description=description,
                priority=priority,
                due_date=due_date,
                folder_id=folder_id if folder_id else None,
                tags=tags
            )
            flash(f'Task "{title}" created successfully!', 'success')
            return redirect(url_for('view_task', task_id=task.id))
        except Exception as e:
            flash(f'Error creating task: {str(e)}', 'error')
            return redirect(url_for('create_task'))
    
    folders = pm.list_folders()
    return render_template('create_task.html', folders=folders)


@app.route('/task/<task_id>')
def view_task(task_id):
    """View a specific task."""
    task = pm.get_task(task_id)
    if not task:
        flash('Task not found', 'error')
        return redirect(url_for('tasks'))
    
    is_timer_running = task_id in active_timers
    
    return render_template('view_task.html', 
                         task=task, 
                         pm=pm, 
                         active_timers=active_timers,
                         is_timer_running=is_timer_running)


@app.route('/task/edit/<task_id>', methods=['GET', 'POST'])
def edit_task(task_id):
    """Edit a task."""
    task = pm.get_task(task_id)
    if not task:
        flash('Task not found', 'error')
        return redirect(url_for('tasks'))
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        status = request.form.get('status')
        priority = request.form.get('priority')
        due_date_str = request.form.get('due_date')
        tags_str = request.form.get('tags', '').strip()
        
        if not title:
            flash('Task title is required', 'error')
            return redirect(url_for('edit_task', task_id=task_id))
        
        tags = [t.strip() for t in tags_str.split(',') if t.strip()]
        due_date = None
        if due_date_str:
            try:
                due_date = datetime.strptime(due_date_str, '%Y-%m-%d')
                if due_date:
                    due_date = PH_TIMEZONE.localize(due_date)
            except ValueError:
                flash('Invalid date format', 'error')
                return redirect(url_for('edit_task', task_id=task_id))
        
        try:
            pm.update_task(
                task_id=task_id,
                title=title,
                description=description,
                status=status,
                priority=priority,
                due_date=due_date,
                tags=tags
            )
            flash('Task updated successfully!', 'success')
            return redirect(url_for('view_task', task_id=task_id))
        except Exception as e:
            flash(f'Error updating task: {str(e)}', 'error')
    
    folders = pm.list_folders()
    return render_template('edit_task.html', task=task, folders=folders)


@app.route('/task/delete/<task_id>', methods=['GET', 'POST'])
def delete_task(task_id):
    """Delete a task with confirmation."""
    task = pm.get_task(task_id)
    if not task:
        flash('Task not found', 'error')
        return redirect(url_for('tasks'))
    
    if request.method == 'POST':
        try:
            task_title = task.title
            pm.delete_task(task_id)
            flash(f'Task "{task_title}" deleted successfully!', 'success')
            return redirect(url_for('tasks'))
        except Exception as e:
            flash(f'Error deleting task: {str(e)}', 'error')
            return redirect(url_for('view_task', task_id=task_id))
    
    return render_template('delete_task.html', task=task)


@app.route('/task/delete-completed', methods=['POST'])
def delete_completed_tasks():
    """Delete all completed tasks."""
    try:
        completed_tasks = pm.list_tasks(status='completed')
        count = len(completed_tasks)
        for task in completed_tasks:
            pm.delete_task(task.id)
        flash(f'Deleted {count} completed tasks successfully!', 'success')
    except Exception as e:
        flash(f'Error deleting completed tasks: {str(e)}', 'error')
    
    return redirect(url_for('tasks'))


@app.route('/task/<task_id>/add_time', methods=['POST'])
def add_time_entry(task_id):
    """Add a time entry to a task."""
    task = pm.get_task(task_id)
    if not task:
        flash('Task not found', 'error')
        return redirect(url_for('tasks'))
    
    duration = request.form.get('duration', type=float)
    description = request.form.get('description', '').strip()
    
    if not duration or duration <= 0:
        flash('Please enter a valid duration', 'error')
        return redirect(url_for('view_task', task_id=task_id))
    
    try:
        pm.add_time_entry_now(task_id, duration, description)
        flash(f'Added {duration} minutes to "{task.title}"', 'success')
    except Exception as e:
        flash(f'Error adding time: {str(e)}', 'error')
    
    return redirect(url_for('view_task', task_id=task_id))


@app.route('/task/<task_id>/move', methods=['POST'])
def move_task(task_id):
    """Move a task to a different folder."""
    task = pm.get_task(task_id)
    if not task:
        flash('Task not found', 'error')
        return redirect(url_for('tasks'))
    
    folder_id = request.form.get('folder_id')
    
    if not folder_id:
        flash('Please select a folder', 'error')
        return redirect(url_for('view_task', task_id=task_id))
    
    try:
        pm.move_task_to_folder(task_id, folder_id)
        flash(f'Moved "{task.title}" to new folder', 'success')
    except Exception as e:
        flash(f'Error moving task: {str(e)}', 'error')
    
    return redirect(url_for('view_task', task_id=task_id))


@app.route('/search')
def search():
    """Search for tasks."""
    query = request.args.get('q', '').strip()
    if not query:
        return redirect(url_for('tasks'))
    
    results = pm.search_tasks(query)
    folders = pm.list_folders()
    
    return render_template('mysearch.html', tasks=results, query=query, folders=folders)


@app.route('/reports')
def reports():
    """View reports and statistics."""
    all_tasks = pm.list_tasks()
    folders = pm.list_folders()
    
    total_tasks = len(all_tasks)
    completed_tasks = len([t for t in all_tasks if t.status == 'completed'])
    
    status_counts = {}
    for task in all_tasks:
        status_counts[task.status] = status_counts.get(task.status, 0) + 1
    
    priority_counts = {}
    for task in all_tasks:
        priority_counts[task.priority] = priority_counts.get(task.priority, 0) + 1
    
    folder_stats = []
    for folder in folders:
        stats = pm.get_folder_statistics(folder.id)
        folder_stats.append(stats)
    
    overdue_tasks = pm.get_overdue_tasks()
    
    folder_time = []
    for folder in folders:
        tasks_in_folder = pm.list_tasks(folder_id=folder.id)
        total_hours = sum(t.get_total_time_hours() for t in tasks_in_folder)
        folder_time.append({
            'name': folder.name,
            'hours': round(total_hours, 2)
        })
    
    return render_template('reports.html',
                         total_tasks=total_tasks,
                         completed_tasks=completed_tasks,
                         completion_rate=round(completed_tasks/total_tasks*100, 2) if total_tasks > 0 else 0,
                         status_counts=status_counts,
                         priority_counts=priority_counts,
                         folder_stats=folder_stats,
                         overdue_tasks=overdue_tasks,
                         folder_time=folder_time)


@app.route('/reports/date-range', methods=['GET', 'POST'])
def reports_date_range():
    """View reports with date range filtering."""
    report_data = None
    start_date = None
    end_date = None
    
    if request.method == 'POST':
        start_date_str = request.form.get('start_date')
        end_date_str = request.form.get('end_date')
        
        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
                
                start_date = PH_TIMEZONE.localize(start_date.replace(hour=0, minute=0, second=0))
                end_date = PH_TIMEZONE.localize(end_date.replace(hour=23, minute=59, second=59))
                
                report_data = pm.get_activity_summary_by_date_range(start_date, end_date)
                
                all_tasks = pm.list_tasks()
                total_tasks = len(all_tasks)
                completed_tasks = len([t for t in all_tasks if t.status == 'completed'])
                
                tasks_created = pm.get_tasks_by_date_range(start_date, end_date)
                
                report_data['tasks_created'] = len(tasks_created)
                report_data['tasks_created_list'] = tasks_created
                report_data['total_tasks'] = total_tasks
                report_data['completed_tasks'] = completed_tasks
                report_data['completion_rate'] = round(completed_tasks/total_tasks*100, 2) if total_tasks > 0 else 0
                
                folders = pm.list_folders()
                folder_time = []
                for folder in folders:
                    hours = pm.get_folder_time_by_date_range(folder.id, start_date, end_date)
                    if hours > 0:
                        folder_time.append({
                            'name': folder.name,
                            'hours': hours
                        })
                report_data['folder_time'] = sorted(folder_time, key=lambda x: x['hours'], reverse=True)
                
            except ValueError as e:
                flash(f'Invalid date format: {str(e)}', 'error')
                return redirect(url_for('reports_date_range'))
    
    if not start_date:
        now = get_ph_time()
        end_date = now
        start_date = now - timedelta(days=30)
    
    return render_template('reports_date_range.html', 
                         report_data=report_data,
                         start_date=start_date.strftime('%Y-%m-%d'),
                         end_date=end_date.strftime('%Y-%m-%d'))


# ============ COMPLETED TASKS REPORT ROUTES ============

@app.route('/reports/completed-tasks')
def completed_tasks_report():
    """View completed tasks report."""
    report = pm.generate_completed_tasks_report()
    text_report = pm.generate_completed_tasks_report_text()
    
    return render_template('completed_tasks_report.html', 
                         report=report, 
                         text_report=text_report)


@app.route('/reports/completed-tasks/download')
def download_completed_tasks_report():
    """Download completed tasks report as text file."""
    text_report = pm.generate_completed_tasks_report_text()
    
    return Response(
        text_report,
        mimetype='text/plain',
        headers={'Content-Disposition': 'attachment; filename=completed_tasks_report.txt'}
    )


@app.route('/api/completed-tasks-report')
def api_completed_tasks_report():
    """API endpoint for completed tasks report."""
    report = pm.generate_completed_tasks_report()
    return jsonify(report)


# ============ API ROUTES ============

@app.route('/api/tasks')
def api_tasks():
    """API endpoint to get tasks in JSON format."""
    tasks = pm.list_tasks()
    return jsonify([task.to_dict() for task in tasks])


@app.route('/api/task/<task_id>')
def api_task(task_id):
    """API endpoint to get a specific task."""
    task = pm.get_task(task_id)
    if not task:
        return jsonify({'error': 'Task not found'}), 404
    return jsonify(task.to_dict())


if __name__ == '__main__':
    os.makedirs('templates', exist_ok=True)
    app.run(debug=True, host='0.0.0.0', port=5000)