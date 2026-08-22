from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, Response
from datetime import datetime, timedelta
import json
import os
import pytz
from project_manager import ProjectManager, Task, Folder, TimeEntry, print_task

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')

# Define Philippine Timezone (UTC+8)
PH_TIMEZONE = pytz.timezone('Asia/Manila')

# Use a persistent storage path
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'project_data.json')

# Shared value sets — single source of truth for every route that validates
# a task's status or priority (edit form, board drag-drop, inline edit,
# bulk actions, quick-add).
VALID_STATUSES = ('pending', 'in_progress', 'completed', 'archived')
VALID_PRIORITIES = ('low', 'medium', 'high')

# Initialize the project manager with the data file
pm = ProjectManager(DATA_FILE)

# Active timers are persisted on the ProjectManager (survive server restarts)
active_timers = pm.active_timers


@app.context_processor
def inject_sidebar_data():
    """Make folder list and active timer count available to every template (sidebar)."""
    return {
        'sidebar_folders': pm.list_folders(),
        'sidebar_active_timer_count': len(active_timers)
    }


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

    pm.start_timer(task_id, now.isoformat(), task.title)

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
        pm.cancel_timer(task_id)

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
    if pm.cancel_timer(task_id):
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
    """List all tasks with filters, sorting, and pagination."""
    status = request.args.get('status')
    priority = request.args.get('priority')
    tag = request.args.get('tag')
    folder_id = request.args.get('folder_id')
    sort_by = request.args.get('sort_by', 'updated_at')
    order = request.args.get('order', 'desc')
    page = request.args.get('page', 1, type=int) or 1

    filtered_tasks = pm.list_tasks(
        folder_id=folder_id if folder_id else None,
        status=status if status else None,
        priority=priority if priority else None,
        tag=tag if tag else None
    )

    filtered_tasks = pm.sort_tasks(filtered_tasks, sort_by=sort_by, order=order)
    pagination = pm.paginate(filtered_tasks, page=page, per_page=10)

    folders = pm.list_folders()
    all_tags = set()
    for task in pm.list_tasks():
        all_tags.update(task.tags)

    return render_template('tasks.html', 
                         tasks=pagination['page_items'],
                         pagination=pagination,
                         folders=folders,
                         all_tags=sorted(all_tags),
                         current_status=status,
                         current_priority=priority,
                         current_tag=tag,
                         current_folder=folder_id,
                         current_sort=sort_by,
                         current_order=order,
                         active_timers=active_timers)


def _apply_to_existing_tasks(task_ids, fn):
    """
    Run fn(task_id) for every id in task_ids that still exists, skipping any
    that were deleted out from under this request. Returns the number
    actually applied (rather than trusting the submitted count), which is
    also what gets shown in the flash message.
    """
    applied = 0
    for tid in task_ids:
        if tid in pm.tasks:
            fn(tid)
            applied += 1
    return applied


@app.route('/tasks/bulk-action', methods=['POST'])
def bulk_task_action():
    """Perform a bulk action (delete/move/status) on selected tasks."""
    task_ids = request.form.getlist('task_ids')
    action = request.form.get('action')

    if not task_ids:
        flash('No tasks selected', 'error')
        return redirect(url_for('tasks'))

    try:
        if action == 'delete':
            count = _apply_to_existing_tasks(task_ids, pm.delete_task)
            flash(f'Deleted {count} task(s)', 'success')
        elif action == 'move':
            folder_id = request.form.get('folder_id')
            if not folder_id:
                flash('Please choose a folder to move to', 'error')
                return redirect(url_for('tasks'))
            count = _apply_to_existing_tasks(task_ids, lambda tid: pm.move_task_to_folder(tid, folder_id))
            flash(f'Moved {count} task(s)', 'success')
        elif action in VALID_STATUSES:
            count = _apply_to_existing_tasks(task_ids, lambda tid: pm.update_task(tid, status=action))
            flash(f'Updated status for {count} task(s)', 'success')
        else:
            flash('Unknown bulk action', 'error')
    except Exception as e:
        flash(f'Error performing bulk action: {str(e)}', 'error')

    return redirect(url_for('tasks'))


@app.route('/board')
def board():
    """Kanban board view of tasks, grouped by status."""
    priority = request.args.get('priority')
    tag = request.args.get('tag')
    folder_id = request.args.get('folder_id')

    filtered_tasks = pm.list_tasks(
        folder_id=folder_id if folder_id else None,
        priority=priority if priority else None,
        tag=tag if tag else None
    )

    columns = [
        {'key': 'pending', 'label': 'Pending', 'icon': 'fa-circle-notch'},
        {'key': 'in_progress', 'label': 'In Progress', 'icon': 'fa-spinner'},
        {'key': 'completed', 'label': 'Completed', 'icon': 'fa-check-circle'},
        {'key': 'archived', 'label': 'Archived', 'icon': 'fa-box-archive'},
    ]
    for col in columns:
        col_tasks = [t for t in filtered_tasks if t.status == col['key']]
        col['tasks'] = pm.sort_tasks(col_tasks, sort_by='updated_at', order='desc')

    folders = pm.list_folders()
    all_tags = set()
    for task in pm.list_tasks():
        all_tags.update(task.tags)

    return render_template('board.html',
                         columns=columns,
                         folders=folders,
                         all_tags=sorted(all_tags),
                         current_priority=priority,
                         current_tag=tag,
                         current_folder=folder_id,
                         active_timers=active_timers)


@app.route('/task/<task_id>/field', methods=['POST'])
def update_task_field(task_id):
    """
    Generic single-field quick-update, used by every quick-edit surface in the
    app: the Kanban board's drag-and-drop, inline editing on the task list,
    and the slide-in panel's status switcher. Replaces what used to be two
    separate near-identical endpoints (update-status / update-priority).
    """
    task = pm.get_task(task_id)
    if not task:
        return jsonify({'error': 'Task not found'}), 404

    payload = request.get_json(silent=True) or {}
    field = request.form.get('field') or payload.get('field')
    value = request.form.get('value') or payload.get('value')

    field_validators = {
        'status': VALID_STATUSES,
        'priority': VALID_PRIORITIES,
    }
    if field not in field_validators:
        return jsonify({'error': 'Unsupported field'}), 400
    if value not in field_validators[field]:
        return jsonify({'error': f'Invalid {field}'}), 400

    pm.update_task(task_id, **{field: value})
    return jsonify({'success': True, 'task_id': task_id, 'field': field, 'value': value})


@app.route('/api/task/quick-add', methods=['POST'])
def quick_add_task():
    """Create a task from just a title — used by the topbar and board quick-add inputs."""
    payload = request.get_json(silent=True) or {}
    title = (request.form.get('title') or payload.get('title') or '').strip()
    if not title:
        return jsonify({'error': 'Title is required'}), 400

    status = request.form.get('status') or payload.get('status') or 'pending'
    if status not in VALID_STATUSES:
        return jsonify({'error': 'Invalid status'}), 400

    folder_id = request.form.get('folder_id') or payload.get('folder_id') or None
    if folder_id and folder_id not in pm.folders:
        return jsonify({'error': 'Folder not found'}), 400

    try:
        task = pm.create_task(title=title, folder_id=folder_id)
        if status != 'pending':
            pm.update_task(task.id, status=status)
            task = pm.get_task(task.id)
    except Exception as e:
        return jsonify({'error': str(e)}), 400

    return jsonify({
        'success': True,
        'task': {
            'id': task.id,
            'title': task.title,
            'status': task.status,
            'priority': task.priority,
            'due_date': task.due_date,
            'tags': task.tags,
            'total_hours': task.get_total_time_hours(),
            'subtasks_total': len(task.subtasks),
            'subtasks_done': sum(1 for s in task.subtasks if s.get('done')),
        }
    })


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


@app.route('/task/<task_id>/panel')
def task_panel(task_id):
    """Render a compact HTML fragment for the slide-in task detail panel."""
    task = pm.get_task(task_id)
    if not task:
        return '<div class="empty-state"><p>Task not found.</p></div>', 404

    is_timer_running = task_id in active_timers
    return render_template('_task_panel.html',
                         task=task,
                         pm=pm,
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


@app.route('/task/<task_id>/subtask/add', methods=['POST'])
def add_subtask(task_id):
    """Add a subtask/checklist item to a task."""
    task = pm.get_task(task_id)
    if not task:
        return jsonify({'error': 'Task not found'}), 404

    title = request.form.get('title', '').strip()
    if not title:
        return jsonify({'error': 'Subtask title is required'}), 400

    subtask = pm.add_subtask(task_id, title)
    return jsonify({'success': True, 'subtask': subtask, 'progress': pm.get_task(task_id).get_subtask_progress()})


@app.route('/task/<task_id>/subtask/<subtask_id>/toggle', methods=['POST'])
def toggle_subtask(task_id, subtask_id):
    """Toggle a subtask's done state."""
    task = pm.get_task(task_id)
    if not task:
        return jsonify({'error': 'Task not found'}), 404

    subtask = pm.toggle_subtask(task_id, subtask_id)
    if subtask is None:
        return jsonify({'error': 'Subtask not found'}), 404

    return jsonify({'success': True, 'subtask': subtask, 'progress': pm.get_task(task_id).get_subtask_progress()})


@app.route('/task/<task_id>/subtask/<subtask_id>/delete', methods=['POST'])
def delete_subtask(task_id, subtask_id):
    """Delete a subtask from a task."""
    task = pm.get_task(task_id)
    if not task:
        return jsonify({'error': 'Task not found'}), 404

    deleted = pm.delete_subtask(task_id, subtask_id)
    if not deleted:
        return jsonify({'error': 'Subtask not found'}), 404

    return jsonify({'success': True, 'progress': pm.get_task(task_id).get_subtask_progress()})


@app.route('/api/dashboard-chart-data')
def api_dashboard_chart_data():
    """API endpoint providing aggregated data for dashboard charts."""
    all_tasks = pm.list_tasks()

    status_counts = {}
    for t in all_tasks:
        status_counts[t.status] = status_counts.get(t.status, 0) + 1

    priority_counts = {}
    for t in all_tasks:
        priority_counts[t.priority] = priority_counts.get(t.priority, 0) + 1

    folder_hours = []
    for folder in pm.list_folders():
        hours = sum(pm.get_task(tid).get_total_time_hours() for tid in folder.task_ids if pm.get_task(tid))
        folder_hours.append({'name': folder.name, 'hours': round(hours, 2)})

    trend = pm.get_weekly_time_trend(14)

    return jsonify({
        'status_counts': status_counts,
        'priority_counts': priority_counts,
        'folder_hours': folder_hours,
        'weekly_trend': trend
    })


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
    debug_mode = os.environ.get('FLASK_ENV', 'development') != 'production'
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=debug_mode, host='0.0.0.0', port=port)