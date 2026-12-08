import mimetypes
from pathlib import PurePosixPath

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible
from supabase import create_client


@deconstructible
class SupabaseStorage(Storage):
    def __init__(self):
        self._client = None
        self._bucket = None

    def _get_bucket(self):
        if self._bucket is None:
            if not settings.SUPABASE_URL or not settings.SUPABASE_SERVICE_ROLE_KEY:
                raise ImproperlyConfigured(
                    'Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY to use artwork storage.'
                )
            self._client = create_client(
                settings.SUPABASE_URL,
                settings.SUPABASE_SERVICE_ROLE_KEY,
            )
            self._bucket = self._client.storage.from_(settings.SUPABASE_STORAGE_BUCKET)
        return self._bucket

    def _open(self, name, mode='rb'):
        if mode not in ('rb', 'r'):
            raise ValueError('Supabase artwork files are read-only.')
        return ContentFile(self._get_bucket().download(name), name=name)

    def _save(self, name, content):
        content_type = (
            getattr(content, 'content_type', None)
            or mimetypes.guess_type(name)[0]
            or 'application/octet-stream'
        )
        self._get_bucket().upload(
            name,
            b''.join(content.chunks()),
            file_options={'content-type': content_type, 'upsert': 'false'},
        )
        return name

    def delete(self, name):
        self._get_bucket().remove([name])

    def exists(self, name):
        path = PurePosixPath(name)
        entries = self._get_bucket().list(
            str(path.parent) if str(path.parent) != '.' else '',
            {'limit': 1000, 'offset': 0, 'search': path.name},
        )
        return any(entry.get('name') == path.name for entry in entries)

    def url(self, name):
        return self._get_bucket().get_public_url(name)
