from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from .models import Artwork
from .storage import SupabaseStorage

User = get_user_model()


class FileCleanupTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            'mika', 'mika@test.com', 'pass12345', role='ARTIST', profile_photo='profiles/old.png')
        self.artwork = Artwork.objects.create(
            user=self.user, title='Forest Walk', image='artworks/old.png')

    def test_deleting_artwork_removes_its_file(self):
        with patch.object(SupabaseStorage, 'delete') as delete:
            with self.captureOnCommitCallbacks(execute=True):
                self.artwork.delete()
        delete.assert_called_once_with('artworks/old.png')

    def test_replacing_image_removes_old_file(self):
        self.artwork.image = 'artworks/new.png'
        with patch.object(SupabaseStorage, 'delete') as delete:
            with self.captureOnCommitCallbacks(execute=True):
                self.artwork.save()
        delete.assert_called_once_with('artworks/old.png')

    def test_editing_other_fields_keeps_file(self):
        self.artwork.title = 'Forest Walk II'
        with patch.object(SupabaseStorage, 'delete') as delete:
            with self.captureOnCommitCallbacks(execute=True):
                self.artwork.save()
        delete.assert_not_called()

    def test_removing_profile_photo_deletes_file(self):
        self.user.profile_photo = None
        with patch.object(SupabaseStorage, 'delete') as delete:
            with self.captureOnCommitCallbacks(execute=True):
                self.user.save()
        delete.assert_called_once_with('profiles/old.png')

    def test_login_style_save_does_not_touch_photo(self):
        with patch.object(SupabaseStorage, 'delete') as delete:
            with self.captureOnCommitCallbacks(execute=True):
                self.user.save(update_fields=['last_login'])
        delete.assert_not_called()