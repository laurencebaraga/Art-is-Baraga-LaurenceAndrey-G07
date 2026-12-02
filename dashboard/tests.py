from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

User = get_user_model()


class DashboardTests(TestCase):
    def setUp(self):
        self.artist = User.objects.create_user('artist1', 'a1@test.com', 'pass12345', role='ARTIST')
        self.admin = User.objects.create_user('admin1', 'ad@test.com', 'pass12345', role='ADMIN')

    def test_root_redirects_artist_to_artist_dashboard(self):
        self.client.force_login(self.artist)
        self.assertRedirects(self.client.get(reverse('dashboard')), reverse('artist_dashboard'))

    def test_root_redirects_admin_to_admin_dashboard(self):
        self.client.force_login(self.admin)
        self.assertRedirects(self.client.get(reverse('dashboard')), reverse('admin_dashboard'))

    def test_artist_cannot_open_admin_dashboard(self):
        self.client.force_login(self.artist)
        self.assertEqual(self.client.get(reverse('admin_dashboard')).status_code, 403)

    def test_admin_cannot_open_artist_dashboard(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse('artist_dashboard')).status_code, 403)

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse('artist_dashboard'))
        self.assertRedirects(response, f"{reverse('login')}?next={reverse('artist_dashboard')}")

    def test_server_error_shows_custom_500_page(self):
        client = Client(raise_request_exception=False)
        client.force_login(self.artist)
        with patch('dashboard.views.render', side_effect=RuntimeError('boom')):
            response = client.get(reverse('artist_dashboard'))
        self.assertEqual(response.status_code, 500)
        self.assertContains(response, 'Something went wrong', status_code=500)
        self.assertNotContains(response, 'Traceback', status_code=500)