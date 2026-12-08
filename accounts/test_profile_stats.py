from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from gallery.models import Artwork, Critique

from .models import Follow
from .stats import profile_stats

User = get_user_model()


class ProfileStatsTests(TestCase):
    def setUp(self):
        self.mika = User.objects.create_user('mika', 'mika@test.com', 'pass12345', role='ARTIST')
        self.theo = User.objects.create_user('theo', 'theo@test.com', 'pass12345', role='ARTIST')
        self.boss = User.objects.create_user('boss', 'boss@test.com', 'pass12345', role='ADMIN')
        art = Artwork.objects.create(
            user=self.mika, title='Forest Walk', image='artworks/a.png', is_seeking_feedback=True)
        Critique.objects.create(artwork=art, critic=self.theo, content='Lovely palette, try warmer light.')
        Follow.objects.create(follower=self.theo, followed=self.mika)

    def test_counts_for_artist_who_received_a_critique(self):
        self.assertEqual(profile_stats(self.mika), {
            'artworks': 1, 'followers': 1, 'following': 0,
            'critiques_given': 0, 'critiques_received': 1,
        })

    def test_counts_for_critic(self):
        self.assertEqual(profile_stats(self.theo), {
            'artworks': 0, 'followers': 0, 'following': 1,
            'critiques_given': 1, 'critiques_received': 0,
        })

    def test_own_profile_has_stats(self):
        self.client.force_login(self.mika)
        response = self.client.get(reverse('profile'))
        self.assertEqual(response.context['stats']['critiques_received'], 1)

    def test_public_profile_of_another_artist(self):
        self.client.force_login(self.mika)
        response = self.client.get(reverse('public_profile', args=['theo']))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['person'], self.theo)

    def test_own_username_redirects_to_profile(self):
        self.client.force_login(self.mika)
        response = self.client.get(reverse('public_profile', args=['mika']))
        self.assertRedirects(response, reverse('profile'))

    def test_admin_has_no_public_profile(self):
        self.client.force_login(self.mika)
        response = self.client.get(reverse('public_profile', args=['boss']))
        self.assertEqual(response.status_code, 404)

    def test_public_profile_requires_login(self):
        url = reverse('public_profile', args=['theo'])
        response = self.client.get(url)
        self.assertRedirects(response, '%s?next=%s' % (reverse('login'), url))