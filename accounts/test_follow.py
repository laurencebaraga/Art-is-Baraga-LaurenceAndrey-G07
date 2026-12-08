from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from gallery.models import Artwork

from .models import Follow

User = get_user_model()


class FollowTests(TestCase):
    def setUp(self):
        self.me = User.objects.create_user('me', 'me@test.com', 'pass12345', role='ARTIST')
        self.friend = User.objects.create_user('friend', 'f@test.com', 'pass12345', role='ARTIST')
        self.boss = User.objects.create_user('boss', 'b@test.com', 'pass12345', role='ADMIN')
        self.url = reverse('follow_toggle', args=[self.friend.pk])

    def test_follow_valid(self):
        self.client.force_login(self.me)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Follow.objects.filter(follower=self.me, followed=self.friend).exists())

    def test_following_again_unfollows(self):
        self.client.force_login(self.me)
        self.client.post(self.url)
        self.client.post(self.url)
        self.assertEqual(Follow.objects.count(), 0)

    def test_database_blocks_duplicate_follow(self):
        Follow.objects.create(follower=self.me, followed=self.friend)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Follow.objects.create(follower=self.me, followed=self.friend)

    def test_database_blocks_self_follow(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Follow.objects.create(follower=self.me, followed=self.me)

    def test_cannot_follow_yourself_through_the_view(self):
        self.client.force_login(self.me)
        self.client.post(reverse('follow_toggle', args=[self.me.pk]))
        self.assertEqual(Follow.objects.count(), 0)

    def test_follow_requires_login(self):
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)
        self.assertEqual(Follow.objects.count(), 0)

    def test_follow_with_get_is_not_allowed(self):
        self.client.force_login(self.me)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 405)

    def test_admin_cannot_follow(self):
        self.client.force_login(self.boss)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Follow.objects.count(), 0)

    def test_cannot_follow_an_admin(self):
        self.client.force_login(self.me)
        response = self.client.post(reverse('follow_toggle', args=[self.boss.pk]))
        self.assertEqual(response.status_code, 404)

    def test_follow_unknown_user_returns_404(self):
        self.client.force_login(self.me)
        response = self.client.post(reverse('follow_toggle', args=[9999]))
        self.assertEqual(response.status_code, 404)


class FollowingFeedTests(TestCase):
    def setUp(self):
        self.me = User.objects.create_user('me', 'me@test.com', 'pass12345', role='ARTIST')
        self.friend = User.objects.create_user('friend', 'f@test.com', 'pass12345', role='ARTIST')
        self.stranger = User.objects.create_user('stranger', 's@test.com', 'pass12345', role='ARTIST')
        Artwork.objects.create(user=self.friend, title='Friend Art', image='artworks/test.png')
        Artwork.objects.create(user=self.stranger, title='Stranger Art', image='artworks/test.png')
        Follow.objects.create(follower=self.me, followed=self.friend)
        self.client.force_login(self.me)

    def test_following_tab_shows_only_followed_artists(self):
        response = self.client.get(reverse('artist_dashboard'), {'tab': 'following'})
        self.assertContains(response, 'Friend Art')
        self.assertNotContains(response, 'Stranger Art')

    def test_for_you_tab_shows_everyone(self):
        response = self.client.get(reverse('artist_dashboard'))
        self.assertContains(response, 'Friend Art')
        self.assertContains(response, 'Stranger Art')

    def test_unknown_tab_falls_back_to_for_you(self):
        response = self.client.get(reverse('artist_dashboard'), {'tab': 'hacked'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Stranger Art')