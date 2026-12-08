from django.apps import AppConfig


class AccountsConfig(AppConfig):
    name = 'accounts'

    def ready(self):
        from artis.file_cleanup import delete_files_with
        from .models import CustomUser
        delete_files_with(CustomUser, 'profile_photo')