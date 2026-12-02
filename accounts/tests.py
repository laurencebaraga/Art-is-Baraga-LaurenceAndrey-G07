from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class StandardFeatureTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            'artist1', 'a1@test.com', 'pass12345', role='ARTIST')

    def test_register_valid(self):
        response = self.client.post(reverse('register'), {
            'username': 'newartist',
            'first_name': 'New',
            'last_name': 'Artist',
            'email': 'new@test.com',
            'art_style': 'digital',
            'password1': 'Str0ngPass!234',
            'password2': 'Str0ngPass!234',
        })
        self.assertRedirects(response, reverse('login'))
        self.assertTrue(User.objects.filter(username='newartist', role='ARTIST').exists())

    def test_register_duplicate_email_rejected(self):
        response = self.client.post(reverse('register'), {
            'username': 'other',
            'first_name': 'Other',
            'last_name': 'Person',
            'email': 'A1@test.com',
            'password1': 'Str0ngPass!234',
            'password2': 'Str0ngPass!234',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'already registered')
        self.assertFalse(User.objects.filter(username='other').exists())

    def test_login_valid(self):
        response = self.client.post(reverse('login'), {
            'username': 'artist1', 'password': 'pass12345'})
        self.assertEqual(response.status_code, 302)

    def test_login_wrong_password_rejected(self):
        response = self.client.post(reverse('login'), {
            'username': 'artist1', 'password': 'wrongpass'})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_logout_requires_post_and_ends_session(self):
        self.client.force_login(self.user)
        self.client.get(reverse('logout'))
        self.assertIn('_auth_user_id', self.client.session)
        self.client.post(reverse('logout'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_profile_requires_login(self):
        response = self.client.get(reverse('profile'))
        self.assertRedirects(response, f"{reverse('login')}?next={reverse('profile')}")

    def test_profile_edit_valid(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('profile_edit'), {
            'first_name': 'Art',
            'last_name': 'Ist',
            'email': 'a1@test.com',
            'art_style': 'watercolor',
            'bio': 'Hello',
            'contact_number': '0917',
        })
        self.assertRedirects(response, reverse('profile'))
        self.user.refresh_from_db()
        self.assertEqual(self.user.art_style, 'watercolor')

    def test_profile_edit_email_used_by_other_user_rejected(self):
        User.objects.create_user('artist2', 'a2@test.com', 'pass12345')
        self.client.force_login(self.user)
        response = self.client.post(reverse('profile_edit'), {
            'first_name': 'Art',
            'last_name': 'Ist',
            'email': 'a2@test.com',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'already used')