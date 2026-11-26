from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User
from .models import Project, Task, TaskComment, Notification, ActivityLog


class TaskFlowWorkflowTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username='madiha_lead', first_name='Madiha', password='StrongPassword123'
        )
        self.teammate = User.objects.create_user(
            username='sara_qa', first_name='Sara', password='StrongPassword123'
        )
        self.outsider = User.objects.create_user(
            username='random_user', first_name='Outsider', password='StrongPassword123'
        )
        self.project = Project.objects.create(
            name='Alpha Release Board',
            description='Sprint deliverables and QA verification.',
            owner=self.owner
        )
        self.project.members.add(self.owner, self.teammate)

    def test_project_access_control_blocks_non_members(self):
        self.client.login(username='random_user', password='StrongPassword123')
        response = self.client.get(reverse('project_board', args=[self.project.id]))
        self.assertRedirects(response, reverse('dashboard'))

    def test_create_edit_move_and_comment_task_flow(self):
        self.client.login(username='madiha_lead', password='StrongPassword123')

        # 1. Create Task assigned to teammate
        self.client.post(reverse('create_task', args=[self.project.id]), {
            'title': 'Implement REST Sync Endpoint',
            'description': 'Return unread notifications and board signature.',
            'status': 'todo',
            'priority': 'high',
            'assignee': self.teammate.id,
        })
        task = Task.objects.get(title='Implement REST Sync Endpoint')
        self.assertEqual(task.priority, 'high')
        self.assertTrue(Notification.objects.filter(recipient=self.teammate).exists())
        self.assertTrue(ActivityLog.objects.filter(project=self.project).exists())

        # 2. Edit Task inline
        self.client.post(reverse('edit_task', args=[task.id]), {
            'title': 'Implement Real-Time Sync Endpoint',
            'description': 'Updated acceptance criteria.',
            'priority': 'medium',
            'assignee': self.teammate.id,
        })
        task.refresh_from_db()
        self.assertEqual(task.title, 'Implement Real-Time Sync Endpoint')
        self.assertEqual(task.priority, 'medium')

        # 3. Move Task to Done & check project progress
        self.client.get(reverse('move_task', args=[task.id, 'done']))
        task.refresh_from_db()
        self.assertEqual(task.status, 'done')
        self.assertEqual(self.project.progress_percent, 100)

        # 4. Post Comment
        self.client.post(reverse('add_comment', args=[task.id]), {
            'content': 'Verified with unit tests!'
        })
        self.assertEqual(TaskComment.objects.filter(task=task).count(), 1)

    def test_live_updates_api_returns_json(self):
        self.client.login(username='madiha_lead', password='StrongPassword123')
        response = self.client.get(reverse('live_updates_api', args=[self.project.id]))
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn('unread_count', payload)
        self.assertIn('state_signature', payload)