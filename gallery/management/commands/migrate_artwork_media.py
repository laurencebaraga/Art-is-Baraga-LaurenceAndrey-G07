from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files import File
from django.core.files.storage import FileSystemStorage
from django.core.management.base import BaseCommand, CommandError

from gallery.models import Artwork
from gallery.storage import SupabaseStorage


class Command(BaseCommand):
    help = 'Upload existing local artwork images and profile photos to Supabase Storage.'

    def handle(self, *args, **options):
        local_storage = FileSystemStorage(location=settings.MEDIA_ROOT)
        supabase_storage = SupabaseStorage()
        targets = [(Artwork, 'image'), (get_user_model(), 'profile_photo')]

        records = []
        for model, field in targets:
            rows = (
                model.objects.exclude(**{field: ''})
                .exclude(**{field + '__isnull': True})
                .only('pk', field)
            )
            records.extend((model, field, row) for row in rows)

        missing = [
            getattr(row, field).name
            for model, field, row in records
            if not supabase_storage.exists(getattr(row, field).name)
            and not local_storage.exists(getattr(row, field).name)
        ]
        if missing:
            raise CommandError(
                '%d file(s) are missing from local MEDIA_ROOT: %s'
                % (len(missing), ', '.join(missing[:5]))
            )

        migrated = 0
        already_uploaded = 0
        for model, field, row in records:
            name = getattr(row, field).name
            if supabase_storage.exists(name):
                already_uploaded += 1
                continue
            with local_storage.open(name, 'rb') as local_file:
                remote_name = supabase_storage.save(name, File(local_file, name=name))
            # update() skips the cleanup signals on purpose
            model.objects.filter(pk=row.pk).update(**{field: remote_name})
            migrated += 1

        self.stdout.write(self.style.SUCCESS(
            'Migrated %d file(s); %d were already in Supabase Storage.'
            % (migrated, already_uploaded)
        ))