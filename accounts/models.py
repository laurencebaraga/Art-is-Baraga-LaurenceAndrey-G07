from django.contrib.auth.models import AbstractUser
from django.db import models
from django.conf import settings
from gallery.storage import SupabaseStorage


class CustomUser(AbstractUser):
    class Role(models.TextChoices):
        ARTIST = 'ARTIST', 'Artist'
        ADMIN = 'ADMIN', 'Administrator'

    role = models.CharField(max_length=10, choices=Role.choices, default=Role.ARTIST)
    art_style = models.CharField(max_length=50, blank=True)
    bio = models.TextField(blank=True)
    contact_number = models.CharField(max_length=20, blank=True)
    profile_photo = models.ImageField(
        upload_to='profiles/', blank=True, null=True, storage=SupabaseStorage(),
    )

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.ADMIN
        super().save(*args, **kwargs)

    def __str__(self):
        return self.username

    

class Follow(models.Model):
    # CASCADE: if a user is deleted, their follow links go with them
    follower = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='following')
    followed = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='followers')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            # BR-06: a user can follow another user only once
            models.UniqueConstraint(fields=['follower', 'followed'], name='unique_follow'),
            # nobody can follow themselves
            models.CheckConstraint(condition=~models.Q(follower=models.F('followed')), name='no_self_follow'),
        ]

    def __str__(self):
        return f'{self.follower} follows {self.followed}'


def following_ids_for(user):
    """IDs of the users this user follows (used to show Follow or Following)."""
    return set(Follow.objects.filter(follower=user).values_list('followed_id', flat=True))