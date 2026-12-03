from datetime import date
import json

from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse

from .models import Task


class AuthViewsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='alice', password='StrongPassword123!')

    def test_index_requires_login(self):
        response = self.client.get(reverse('todo_list'))
        self.assertRedirects(response, f"{reverse('login')}?next={reverse('todo_list')}")

    def test_authenticated_user_redirected_from_login_and_signup(self):
        self.client.force_login(self.user)
        self.assertRedirects(self.client.get(reverse('login')), reverse('todo_list'))
        self.assertRedirects(self.client.get(reverse('signup')), reverse('todo_list'))

    def test_logout_requires_post(self):
        self.client.force_login(self.user)
        get_resp = self.client.get(reverse('logout'))
        self.assertEqual(get_resp.status_code, 405)

        post_resp = self.client.post(reverse('logout'))
        self.assertRedirects(post_resp, reverse('login'))

    def test_signup_creates_user_and_logs_in(self):
        response = self.client.post(reverse('signup'), {
            'username': 'bob',
            'password1': 'StrongPassword123!',
            'password2': 'StrongPassword123!',
        })
        self.assertRedirects(response, reverse('todo_list'))
        self.assertTrue(User.objects.filter(username='bob').exists())


class TaskApiTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username='alice', password='StrongPassword123!')
        self.bob = User.objects.create_user(username='bob', password='StrongPassword123!')
        self.alice_task = Task.objects.create(
            user=self.alice,
            description='Write unit tests',
            due_date=date(2026, 12, 10),
        )

    def test_unauthenticated_api_returns_401_json(self):
        response = self.client.get(reverse('api_tasks_list_create'))
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()['error'], 'Authentication required.')

    def test_csrf_is_enforced_on_api_post(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.alice)
        response = csrf_client.post(
            reverse('api_tasks_list_create'),
            data=json.dumps({'description': 'CSRF test'}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 403)

    def test_list_returns_only_owned_tasks(self):
        Task.objects.create(user=self.bob, description='Bob private task')
        self.client.force_login(self.alice)
        response = self.client.get(reverse('api_tasks_list_create'))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['description'], 'Write unit tests')

    def test_create_task_and_validation(self):
        self.client.force_login(self.alice)

        # Valid create
        resp = self.client.post(
            reverse('api_tasks_list_create'),
            data=json.dumps({'description': '  Ship feature  ', 'due_date': '2026-12-15'}),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.json()['description'], 'Ship feature')
        self.assertEqual(resp.json()['status'], 'in-progress')

        # Whitespace description rejected
        bad_desc = self.client.post(
            reverse('api_tasks_list_create'),
            data=json.dumps({'description': '   '}),
            content_type='application/json',
        )
        self.assertEqual(bad_desc.status_code, 400)

        # Invalid JSON rejected
        bad_json = self.client.post(
            reverse('api_tasks_list_create'),
            data='{not-json',
            content_type='application/json',
        )
        self.assertEqual(bad_json.status_code, 400)

        # Invalid date rejected
        bad_date = self.client.post(
            reverse('api_tasks_list_create'),
            data=json.dumps({'description': 'Test', 'due_date': '15-12-2026'}),
            content_type='application/json',
        )
        self.assertEqual(bad_date.status_code, 400)

        # Invalid status rejected
        bad_status = self.client.post(
            reverse('api_tasks_list_create'),
            data=json.dumps({'description': 'Test', 'status': 'bogus'}),
            content_type='application/json',
        )
        self.assertEqual(bad_status.status_code, 400)

    def test_status_transition_sets_and_clears_complete_date(self):
        self.client.force_login(self.alice)
        url = reverse('api_tasks_retrieve_update_delete', args=[self.alice_task.pk])

        resp_complete = self.client.patch(
            url,
            data=json.dumps({'status': 'complete'}),
            content_type='application/json',
        )
        self.assertEqual(resp_complete.status_code, 200)
        self.assertEqual(resp_complete.json()['complete_date'], date.today().isoformat())

        resp_reopen = self.client.patch(
            url,
            data=json.dumps({'status': 'in-progress'}),
            content_type='application/json',
        )
        self.assertEqual(resp_reopen.status_code, 200)
        self.assertIsNone(resp_reopen.json()['complete_date'])

    def test_idor_protection_blocks_other_users(self):
        self.client.force_login(self.bob)
        url = reverse('api_tasks_retrieve_update_delete', args=[self.alice_task.pk])

        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(
            self.client.patch(url, data=json.dumps({'status': 'complete'}), content_type='application/json').status_code,
            404,
        )
        self.assertEqual(self.client.delete(url).status_code, 404)
        self.assertTrue(Task.objects.filter(pk=self.alice_task.pk).exists())

    def test_delete_returns_204_empty_body(self):
        self.client.force_login(self.alice)
        url = reverse('api_tasks_retrieve_update_delete', args=[self.alice_task.pk])
        resp = self.client.delete(url)
        self.assertEqual(resp.status_code, 204)
        self.assertEqual(resp.content, b'')
        self.assertFalse(Task.objects.filter(pk=self.alice_task.pk).exists())
