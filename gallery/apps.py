from django.apps import AppConfig


class GalleryConfig(AppConfig):
    name = 'gallery'

    def ready(self):
        from artis.file_cleanup import delete_files_with
        from .models import Artwork
        delete_files_with(Artwork, 'image')