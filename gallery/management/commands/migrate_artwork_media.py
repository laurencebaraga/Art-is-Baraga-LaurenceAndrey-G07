from django.conf import settings
from django.core.files import File
from django.core.files.storage import FileSystemStorage
from django.core.management.base import BaseCommand, CommandError

from gallery.models import Artwork
from gallery.storage import SupabaseStorage


class Command(BaseCommand):
    help = 'Upload existing local artwork files to Supabase Storage.'

    def handle(self, *args, **options):
        local_storage = FileSystemStorage(location=settings.MEDIA_ROOT)
        supabase_storage = SupabaseStorage()
        artworks = list(Artwork.objects.exclude(image='').only('pk', 'image'))

        missing = [
            artwork.image.name
            for artwork in artworks
            if not supabase_storage.exists(artwork.image.name)
            and not local_storage.exists(artwork.image.name)
        ]
        if missing:
            raise CommandError(
                f'{len(missing)} artwork image file(s) are missing from local MEDIA_ROOT.'
            )

        migrated = 0
        already_uploaded = 0
        for artwork in artworks:
            name = artwork.image.name
            if supabase_storage.exists(name):
                already_uploaded += 1
                continue

            with local_storage.open(name, 'rb') as local_file:
                remote_name = supabase_storage.save(name, File(local_file, name=name))

            artwork.image.name = remote_name
            artwork.save(update_fields=['image'])
            migrated += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Migrated {migrated} artwork image(s); '
                f'{already_uploaded} were already in Supabase Storage.'
            )
        )
