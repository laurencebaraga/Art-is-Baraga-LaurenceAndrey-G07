from unittest.mock import Mock, patch

from django.core.files.base import ContentFile
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase
from django.test.utils import override_settings

from .storage import SupabaseStorage


class SupabaseStorageTests(SimpleTestCase):
    def setUp(self):
        self.storage = SupabaseStorage()
        self.bucket = Mock()
        patcher = patch.object(self.storage, '_get_bucket', return_value=self.bucket)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_saves_upload_with_content_type(self):
        self.bucket.list.return_value = []

        name = self.storage.save(
            'artworks/test.png',
            ContentFile(b'image bytes', name='test.png'),
        )

        self.assertEqual(name, 'artworks/test.png')
        self.bucket.upload.assert_called_once_with(
            'artworks/test.png',
            b'image bytes',
            file_options={'content-type': 'image/png', 'upsert': 'false'},
        )

    def test_builds_public_url_from_bucket(self):
        self.bucket.get_public_url.return_value = (
            'https://project.supabase.co/storage/v1/object/public/artworks/test.png'
        )

        self.assertEqual(
            self.storage.url('artworks/test.png'),
            'https://project.supabase.co/storage/v1/object/public/artworks/test.png',
        )

    def test_checks_file_presence_in_its_bucket_folder(self):
        self.bucket.list.return_value = [{'name': 'test.png'}]

        self.assertTrue(self.storage.exists('artworks/test.png'))
        self.bucket.list.assert_called_once_with(
            'artworks',
            {'limit': 1000, 'offset': 0, 'search': 'test.png'},
        )

    @override_settings(SUPABASE_URL='', SUPABASE_SERVICE_ROLE_KEY='')
    def test_requires_supabase_credentials(self):
        with self.assertRaisesMessage(ImproperlyConfigured, 'SUPABASE_URL'):
            SupabaseStorage()._get_bucket()
