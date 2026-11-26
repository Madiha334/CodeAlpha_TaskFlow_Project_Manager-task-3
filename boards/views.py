from datetime import date, timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Q
from .models import Project, Task, TaskComment, Notification, ActivityLog


def log_activity(project, actor, action_text):
    ActivityLog.objects.create(project=project, actor=actor, action=action_text)


def seed_demo_workspace(current_user):
    """Ensure demo teammates and a starter group project exist on first visit."""
    alex, _ = User.objects.get_or_create(
        username='alex_ui',
        defaults={'first_name': 'Alex', 'last_name': 'Rivera', 'email': 'alex@taskflow.dev'}
    )
    if not alex.has_usable_password():
        alex.set_password('demo12345')
        alex.save()

    sara, _ = User.objects.get_or_create(
        username='sara_dev',
        defaults={'first_name': 'Sara', 'last_name': 'Khan', 'email': 'sara@taskflow.dev'}
    )
    if not sara.has_usable_password():
        sara.set_password('demo12345')
        sara.save()

    if not Project.objects.filter(Q(owner=current_user) | Q(members=current_user)).exists():
        project = Project.objects.create(
            name='VibeLaunch Product Sprint',
            description='Collaborative launch workspace for UI/UX design, Django APIs, and QA testing.',
            owner=current_user,
            accent_color='#6D2C5F'
        )
        project.members.add(current_user, alex, sara)

        t1 = Task.objects.create(
            project=project,
            title='Design Kanban Board & Task Cards',
            description='Finalize plum & blush gradient UI, responsive columns, and priority badges.',
            status='done',
            priority='high',
            assignee=alex,
            created_by=current_user,
            due_date=date.today() + timedelta(days=1)
        )
        t2 = Task.objects.create(
            project=project,
            title='Build Task Assignment & Real-Time Notifications',
            description='Trigger live notifications whenever tasks are assigned, edited, moved, or commented on.',
            status='in_progress',
            priority='high',
            assignee=current_user,
            created_by=sara,
            due_date=date.today() + timedelta(days=3)
        )
        t3 = Task.objects.create(
            project=project,
            title='Write End-to-End API & Permissions Tests',
            description='Verify project member access controls and comment threads across boards.',
            status='todo',
            priority='medium',
            assignee=sara,
            created_by=current_user,
            due_date=date.today() + timedelta(days=5)
        )

        TaskComment.objects.create(
            task=t1,
            author=alex,
            content='Uploaded the final task card styles—ready for sprint review!'
        )
        TaskComment.objects.create(
            task=t2,
            author=sara,
            content='Live notification bell and status transitions are synced across the board.'
        )

        log_activity(project, current_user, f'created project "{project.name}"')
        log_activity(project, alex, f'completed "{t1.title}"')
        log_activity(project, sara, f'commented on "{t2.title}"')

        Notification.objects.create(
            recipient=current_user,
            message='Sara Khan assigned you "Build Task Assignment & Real-Time Notifications"',
            link=f'/project/{project.id}/'
        )
        Notification.objects.create(
            recipient=current_user,
            message='Alex Rivera commented on "Design Kanban Board & Task Cards"',
            link=f'/project/{project.id}/'
        )


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '').strip()

        if not username or not password:
            messages.error(request, 'Username and password are required.')
        elif User.objects.filter(username__iexact=username).exists():
            messages.error(request, 'That username is already taken. Please try another one.')
        else:
            user = User.objects.create_user(
                username=username, first_name=first_name or username, email=email, password=password
            )
            login(request, user)
            seed_demo_workspace(user)
            messages.success(request, f'Welcome to TaskFlow, {user.first_name}!')
            return redirect('dashboard')
    return render(request, 'register.html')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            seed_demo_workspace(user)
            return redirect('dashboard')
        messages.error(request, 'Invalid username or password.')
    return render(request, 'login.html')


def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def dashboard(request):
    seed_demo_workspace(request.user)
    projects = Project.objects.filter(
        Q(owner=request.user) | Q(members=request.user)
    ).distinct()
    all_users = User.objects.exclude(id=request.user.id)
    notifications = request.user.notifications.all()[:8]
    unread_count = request.user.notifications.filter(is_read=False).count()
    my_tasks = Task.objects.filter(assignee=request.user).exclude(status='done')[:6]

    return render(request, 'dashboard.html', {
        'projects': projects,
        'all_users': all_users,
        'notifications': notifications,
        'unread_count': unread_count,
        'my_tasks': my_tasks,
    })


@login_required
def create_project(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()
        accent_color = request.POST.get('accent_color', '#6D2C5F')
        member_ids = request.POST.getlist('members')

        if name:
            project = Project.objects.create(
                name=name,
                description=description,
                owner=request.user,
                accent_color=accent_color
            )
            project.members.add(request.user)
            log_activity(project, request.user, f'created project "{project.name}"')
            for uid in member_ids:
                member = User.objects.filter(id=uid).first()
                if member:
                    project.members.add(member)
                    if member != request.user:
                        Notification.objects.create(
                            recipient=member,
                            message=f'{request.user.first_name or request.user.username} added you to project "{project.name}"',
                            link=f'/project/{project.id}/'
                        )
            messages.success(request, f'Project "{project.name}" created!')
            return redirect('project_board', project_id=project.id)
    return redirect('dashboard')


@login_required
def project_board(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    if request.user != project.owner and request.user not in project.members.all():
        messages.error(request, 'You do not have access to this project.')
        return redirect('dashboard')

    priority_filter = request.GET.get('priority', '')
    search_query = request.GET.get('q', '').strip()

    tasks = project.tasks.select_related('assignee', 'created_by').prefetch_related('comments__author')
    if priority_filter in ['low', 'medium', 'high']:
        tasks = tasks.filter(priority=priority_filter)
    if search_query:
        tasks = tasks.filter(Q(title__icontains=search_query) | Q(description__icontains=search_query))

    todo_tasks = tasks.filter(status='todo')
    in_progress_tasks = tasks.filter(status='in_progress')
    done_tasks = tasks.filter(status='done')

    available_users = User.objects.exclude(id__in=project.members.values_list('id', flat=True))
    notifications = request.user.notifications.all()[:8]
    unread_count = request.user.notifications.filter(is_read=False).count()
    activities = project.activities.select_related('actor')[:12]

    return render(request, 'board.html', {
        'project': project,
        'todo_tasks': todo_tasks,
        'in_progress_tasks': in_progress_tasks,
        'done_tasks': done_tasks,
        'available_users': available_users,
        'priority_filter': priority_filter,
        'search_query': search_query,
        'notifications': notifications,
        'unread_count': unread_count,
        'activities': activities,
    })


@login_required
def add_member(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    if request.method == 'POST':
        user_id = request.POST.get('user_id')
        member = User.objects.filter(id=user_id).first()
        if member and member not in project.members.all():
            project.members.add(member)
            log_activity(project, request.user, f'added @{member.username} to the team')
            Notification.objects.create(
                recipient=member,
                message=f'{request.user.first_name or request.user.username} added you to "{project.name}"',
                link=f'/project/{project.id}/'
            )
            messages.success(request, f'{member.first_name or member.username} added to team!')
    return redirect('project_board', project_id=project.id)


@login_required
def create_task(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        status = request.POST.get('status', 'todo')
        priority = request.POST.get('priority', 'medium')
        assignee_id = request.POST.get('assignee')
        due_date = request.POST.get('due_date') or None

        if title:
            assignee = User.objects.filter(id=assignee_id).first() if assignee_id else None
            task = Task.objects.create(
                project=project,
                title=title,
                description=description,
                status=status,
                priority=priority,
                assignee=assignee,
                created_by=request.user,
                due_date=due_date
            )
            log_activity(project, request.user, f'created task "{task.title}"')
            if assignee and assignee != request.user:
                Notification.objects.create(
                    recipient=assignee,
                    message=f'{request.user.first_name or request.user.username} assigned you "{task.title}" in {project.name}',
                    link=f'/project/{project.id}/'
                )
            messages.success(request, 'Task card added to board!')
    return redirect('project_board', project_id=project.id)


@login_required
def edit_task(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        priority = request.POST.get('priority', task.priority)
        assignee_id = request.POST.get('assignee')
        due_date = request.POST.get('due_date') or None

        if title:
            old_assignee = task.assignee
            new_assignee = User.objects.filter(id=assignee_id).first() if assignee_id else None

            task.title = title
            task.description = description
            if priority in ['low', 'medium', 'high']:
                task.priority = priority
            task.assignee = new_assignee
            task.due_date = due_date
            task.save()

            log_activity(task.project, request.user, f'updated task "{task.title}"')
            if new_assignee and new_assignee != old_assignee and new_assignee != request.user:
                Notification.objects.create(
                    recipient=new_assignee,
                    message=f'{request.user.first_name or request.user.username} assigned you "{task.title}"',
                    link=f'/project/{task.project.id}/'
                )
            messages.success(request, f'Updated "{task.title}"!')
    return redirect('project_board', project_id=task.project.id)


@login_required
def move_task(request, task_id, new_status):
    task = get_object_or_404(Task, id=task_id)
    if new_status in ['todo', 'in_progress', 'done']:
        task.status = new_status
        task.save()
        log_activity(task.project, request.user, f'moved "{task.title}" to {task.get_status_display()}')
        if task.assignee and task.assignee != request.user:
            Notification.objects.create(
                recipient=task.assignee,
                message=f'{request.user.first_name or request.user.username} moved "{task.title}" to {task.get_status_display()}',
                link=f'/project/{task.project.id}/'
            )
    return redirect('project_board', project_id=task.project.id)


@login_required
def delete_task(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    project = task.project
    if request.method == 'POST':
        title = task.title
        task.delete()
        log_activity(project, request.user, f'deleted task "{title}"')
        messages.success(request, 'Task deleted.')
    return redirect('project_board', project_id=project.id)


@login_required
def add_comment(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    if request.method == 'POST':
        content = request.POST.get('content', '').strip()
        if content:
            TaskComment.objects.create(task=task, author=request.user, content=content)
            log_activity(task.project, request.user, f'commented on "{task.title}"')
            notify_targets = set()
            if task.assignee and task.assignee != request.user:
                notify_targets.add(task.assignee)
            if task.created_by != request.user:
                notify_targets.add(task.created_by)
            for target in notify_targets:
                Notification.objects.create(
                    recipient=target,
                    message=f'{request.user.first_name or request.user.username} commented on "{task.title}": "{content[:45]}"',
                    link=f'/project/{task.project.id}/'
                )
            messages.success(request, 'Comment posted!')
    return redirect('project_board', project_id=task.project.id)


@login_required
def mark_notifications_read(request):
    request.user.notifications.filter(is_read=False).update(is_read=True)
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'status': 'ok'})
    return redirect(request.META.get('HTTP_REFERER', '/'))


@login_required
def live_updates_api(request, project_id):
    """Real-time sync endpoint for live notifications, activity feed, and board state."""
    project = get_object_or_404(Project, id=project_id)
    unread_count = request.user.notifications.filter(is_read=False).count()
    latest_notifications = [
        {'message': n.message, 'is_read': n.is_read, 'link': n.link}
        for n in request.user.notifications.all()[:5]
    ]
    latest_task = project.tasks.order_by('-updated_at').first()
    latest_comment = TaskComment.objects.filter(task__project=project).order_by('-created_at').first()
    latest_activity = project.activities.first()

    state_signature = (
        f"{project.tasks.count()}-"
        f"{latest_task.updated_at.timestamp() if latest_task else 0}-"
        f"{latest_comment.id if latest_comment else 0}-"
        f"{latest_activity.id if latest_activity else 0}"
    )
    return JsonResponse({
        'unread_count': unread_count,
        'notifications': latest_notifications,
        'state_signature': state_signature,
        'progress': project.progress_percent,
    })