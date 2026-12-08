import tempfile

from django.contrib.auth import get_user_model
from django.core.files.storage import FileSystemStorage
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Artwork, Like, Tag

User = get_user_model()
TEMP_MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class GallerySearchTests(TestCase):
    def setUp(self):
        image_field = Artwork._meta.get_field('image')
        supabase_storage = image_field.storage
        image_field.storage = FileSystemStorage(location=TEMP_MEDIA)
        self.addCleanup(setattr, image_field, 'storage', supabase_storage)

        self.mika = User.objects.create_user('mika', 'mika@test.com', 'pass12345', role='ARTIST')
        self.theo = User.objects.create_user('theo', 'theo@test.com', 'pass12345', role='ARTIST')
        self.forest = Artwork.objects.create(
            user=self.mika, title='Forest Walk', image='artworks/a.png', is_seeking_feedback=True)
        self.city = Artwork.objects.create(
            user=self.theo, title='City Lights', description='A night study', image='artworks/b.png')
        digital = Tag.objects.create(tag_name='digital')
        ink = Tag.objects.create(tag_name='ink')
        self.forest.tags.set([digital])
        self.city.tags.set([digital, ink])
        self.client.force_login(self.mika)

    def titles(self, **params):
        response = self.client.get(reverse('gallery'), params)
        self.assertEqual(response.status_code, 200)
        return {a.title for a in response.context['artworks']}

    def test_no_filters_lists_everything(self):
        self.assertEqual(self.titles(), {'Forest Walk', 'City Lights'})

    def test_text_search_matches_title(self):
        self.assertEqual(self.titles(q='forest'), {'Forest Walk'})

    def test_text_search_matches_description(self):
        self.assertEqual(self.titles(q='night'), {'City Lights'})

    def test_text_search_matches_artist_username(self):
        self.assertEqual(self.titles(q='theo'), {'City Lights'})

    def test_text_search_matches_tag(self):
        self.assertEqual(self.titles(q='ink'), {'City Lights'})

    def test_tag_filter(self):
        self.assertEqual(self.titles(tag='digital'), {'Forest Walk', 'City Lights'})
        self.assertEqual(self.titles(tag='#INK'), {'City Lights'})

    def test_artist_filter(self):
        self.assertEqual(self.titles(artist='@mika'), {'Forest Walk'})

    def test_feedback_filter(self):
        self.assertEqual(self.titles(feedback='1'), {'Forest Walk'})

    def test_filters_combine(self):
        self.assertEqual(self.titles(tag='digital', feedback='1'), {'Forest Walk'})

    def test_no_match_shows_message(self):
        response = self.client.get(reverse('gallery'), {'q': 'zzzz'})
        self.assertContains(response, 'No artworks match your search.')

    def test_tag_filter_does_not_inflate_counts(self):
        Like.objects.create(user=self.theo, artwork=self.forest)
        response = self.client.get(reverse('gallery'), {'tag': 'digital'})
        forest = next(a for a in response.context['artworks'] if a.pk == self.forest.pk)
        self.assertEqual(forest.like_count, 1)
        self.assertEqual(forest.comment_count, 0)