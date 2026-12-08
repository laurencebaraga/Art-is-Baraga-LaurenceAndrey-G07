import io
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.files.storage import FileSystemStorage
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from django.db import IntegrityError, transaction

from .models import Artwork, Comment, Critique, Like

User = get_user_model()
TEMP_MEDIA = tempfile.mkdtemp()


def make_image(name='test.png', fmt='PNG'):
    buffer = io.BytesIO()
    Image.new('RGB', (10, 10), 'red').save(buffer, fmt)
    return SimpleUploadedFile(name, buffer.getvalue(), content_type=f'image/{fmt.lower()}')


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class ArtworkTests(TestCase):
    def setUp(self):
        image_field = Artwork._meta.get_field('image')
        supabase_storage = image_field.storage
        image_field.storage = FileSystemStorage(location=TEMP_MEDIA)
        self.addCleanup(setattr, image_field, 'storage', supabase_storage)

        self.artist1 = User.objects.create_user('artist1', 'a1@test.com', 'pass12345', role='ARTIST')
        self.artist2 = User.objects.create_user('artist2', 'a2@test.com', 'pass12345', role='ARTIST')
        self.admin = User.objects.create_user('admin1', 'ad@test.com', 'pass12345', role='ADMIN')
        self.artwork = Artwork.objects.create(
            user=self.artist1,
            title='Sunset',
            image='artworks/test.png',
            is_seeking_feedback=True,
        )

    def test_upload_artwork_valid(self):
        self.client.force_login(self.artist1)
        response = self.client.post(reverse('artwork_create'), {
            'title': 'My Art',
            'description': 'Practice piece',
            'image': make_image(),
            'tags_input': 'digital, traditional',
            'is_seeking_feedback': 'on',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Artwork.objects.count(), 2)
        new_art = Artwork.objects.get(title='My Art')
        self.assertEqual(new_art.user, self.artist1)
        self.assertEqual(new_art.tags.count(), 2)

    def test_upload_artwork_short_title_rejected(self):
        self.client.force_login(self.artist1)
        response = self.client.post(reverse('artwork_create'), {
            'title': 'ab',
            'image': make_image(),
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'at least 3 characters')
        self.assertEqual(Artwork.objects.count(), 1)

    def test_upload_gif_image_rejected(self):
        self.client.force_login(self.artist1)
        response = self.client.post(reverse('artwork_create'), {
            'title': 'Gif Art',
            'image': make_image('test.gif', 'GIF'),
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Only JPG and PNG')
        self.assertEqual(Artwork.objects.count(), 1)

    def test_gallery_requires_login(self):
        response = self.client.get(reverse('gallery'))
        self.assertRedirects(response, f"{reverse('login')}?next={reverse('gallery')}")

    def test_admin_cannot_upload_artwork(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse('artwork_create'))
        self.assertEqual(response.status_code, 403)

    def test_unknown_artwork_shows_custom_404(self):
        self.client.force_login(self.artist1)
        response = self.client.get(reverse('artwork_detail', args=[9999]))
        self.assertContains(response, 'Page Not Found', status_code=404)

    def test_cannot_edit_other_users_artwork(self):
        self.client.force_login(self.artist2)
        response = self.client.get(reverse('artwork_update', args=[self.artwork.pk]))
        self.assertEqual(response.status_code, 404)

    def test_cannot_delete_other_users_artwork(self):
        self.client.force_login(self.artist2)
        response = self.client.post(reverse('artwork_delete', args=[self.artwork.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Artwork.objects.filter(pk=self.artwork.pk).exists())

    def test_owner_can_delete_own_artwork(self):
        self.client.force_login(self.artist1)
        response = self.client.post(reverse('artwork_delete', args=[self.artwork.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Artwork.objects.filter(pk=self.artwork.pk).exists())


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class CritiqueTests(TestCase):
    def setUp(self):
        self.artist1 = User.objects.create_user('artist1', 'a1@test.com', 'pass12345', role='ARTIST')
        self.artist2 = User.objects.create_user('artist2', 'a2@test.com', 'pass12345', role='ARTIST')
        self.artwork = Artwork.objects.create(
            user=self.artist1,
            title='Sunset',
            image='artworks/test.png',
            is_seeking_feedback=True,
        )
        self.url = reverse('critique_create', args=[self.artwork.pk])

    def test_critique_valid(self):
        self.client.force_login(self.artist2)
        response = self.client.post(self.url, {'content': 'Nice colors, but check the anatomy.'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Critique.objects.count(), 1)
        self.assertEqual(Critique.objects.first().critic, self.artist2)

    def test_critique_too_short_rejected(self):
        self.client.force_login(self.artist2)
        self.client.post(self.url, {'content': 'short'})
        self.assertEqual(Critique.objects.count(), 0)

    def test_cannot_critique_own_artwork(self):
        self.client.force_login(self.artist1)
        self.client.post(self.url, {'content': 'I think my own work is great.'})
        self.assertEqual(Critique.objects.count(), 0)

    def test_cannot_critique_post_not_seeking_feedback(self):
        self.artwork.is_seeking_feedback = False
        self.artwork.save()
        self.client.force_login(self.artist2)
        self.client.post(self.url, {'content': 'This post did not ask for feedback.'})
        self.assertEqual(Critique.objects.count(), 0)

    def test_only_one_critique_per_artwork(self):
        self.client.force_login(self.artist2)
        self.client.post(self.url, {'content': 'First critique, long enough.'})
        self.client.post(self.url, {'content': 'Second critique, long enough.'})
        self.assertEqual(Critique.objects.count(), 1)

    def test_cannot_edit_other_users_critique(self):
        critique = Critique.objects.create(artwork=self.artwork, critic=self.artist2, content='A valid critique here.')
        self.client.force_login(self.artist1)
        response = self.client.get(reverse('critique_update', args=[critique.pk]))
        self.assertEqual(response.status_code, 404)

    def test_critique_delete_with_get_does_not_delete(self):
        critique = Critique.objects.create(artwork=self.artwork, critic=self.artist2, content='A valid critique here.')
        self.client.force_login(self.artist2)
        self.client.get(reverse('critique_delete', args=[critique.pk]))
        self.assertTrue(Critique.objects.filter(pk=critique.pk).exists())

    def test_deleting_artwork_deletes_its_critiques(self):
        Critique.objects.create(artwork=self.artwork, critic=self.artist2, content='A valid critique here.')
        self.client.force_login(self.artist1)
        self.client.post(reverse('artwork_delete', args=[self.artwork.pk]))
        self.assertEqual(Critique.objects.count(), 0)

        

@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class LikeCommentTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user('owner', 'o@test.com', 'pass12345', role='ARTIST')
        self.other = User.objects.create_user('other', 'x@test.com', 'pass12345', role='ARTIST')
        self.artwork = Artwork.objects.create(user=self.owner, title='Sunset', image='artworks/test.png')
        self.like_url = reverse('like_toggle', args=[self.artwork.pk])
        self.comment_url = reverse('comment_create', args=[self.artwork.pk])

    def test_like_valid(self):
        self.client.force_login(self.other)
        response = self.client.post(self.like_url)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Like.objects.filter(artwork=self.artwork).count(), 1)

    def test_liking_twice_removes_the_like(self):
        self.client.force_login(self.other)
        self.client.post(self.like_url)
        self.client.post(self.like_url)
        self.assertEqual(Like.objects.count(), 0)

    def test_database_blocks_duplicate_like(self):
        Like.objects.create(user=self.other, artwork=self.artwork)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Like.objects.create(user=self.other, artwork=self.artwork)

    def test_like_requires_login(self):
        response = self.client.post(self.like_url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)
        self.assertEqual(Like.objects.count(), 0)

    def test_like_with_get_is_not_allowed(self):
        self.client.force_login(self.other)
        response = self.client.get(self.like_url)
        self.assertEqual(response.status_code, 405)

    def test_like_unknown_artwork_returns_404(self):
        self.client.force_login(self.other)
        response = self.client.post(reverse('like_toggle', args=[9999]))
        self.assertEqual(response.status_code, 404)

    def test_like_ignores_redirect_to_other_website(self):
        self.client.force_login(self.other)
        response = self.client.post(self.like_url, {'next': 'https://evil.example.com/'})
        self.assertEqual(response.url, reverse('artwork_detail', args=[self.artwork.pk]))

    def test_comment_valid(self):
        self.client.force_login(self.other)
        response = self.client.post(self.comment_url, {'content': 'Love the colors!'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Comment.objects.count(), 1)
        self.assertEqual(Comment.objects.first().user, self.other)

    def test_comment_too_short_rejected(self):
        self.client.force_login(self.other)
        self.client.post(self.comment_url, {'content': 'a'})
        self.assertEqual(Comment.objects.count(), 0)

    def test_comment_requires_login(self):
        response = self.client.post(self.comment_url, {'content': 'Nice work!'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Comment.objects.count(), 0)

    def test_cannot_edit_other_users_comment(self):
        comment = Comment.objects.create(artwork=self.artwork, user=self.other, content='Nice work!')
        self.client.force_login(self.owner)
        response = self.client.get(reverse('comment_update', args=[comment.pk]))
        self.assertEqual(response.status_code, 404)

    def test_cannot_delete_other_users_comment(self):
        comment = Comment.objects.create(artwork=self.artwork, user=self.other, content='Nice work!')
        self.client.force_login(self.owner)
        response = self.client.post(reverse('comment_delete', args=[comment.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Comment.objects.filter(pk=comment.pk).exists())

    def test_owner_can_delete_own_comment(self):
        comment = Comment.objects.create(artwork=self.artwork, user=self.other, content='Nice work!')
        self.client.force_login(self.other)
        response = self.client.post(reverse('comment_delete', args=[comment.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Comment.objects.count(), 0)

    def test_deleting_artwork_deletes_likes_and_comments(self):
        Like.objects.create(user=self.other, artwork=self.artwork)
        Comment.objects.create(artwork=self.artwork, user=self.other, content='Nice work!')
        self.client.force_login(self.owner)
        self.client.post(reverse('artwork_delete', args=[self.artwork.pk]))
        self.assertEqual(Like.objects.count(), 0)
        self.assertEqual(Comment.objects.count(), 0)