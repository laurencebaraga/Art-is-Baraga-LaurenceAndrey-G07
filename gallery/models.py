from django.conf import settings
from django.core.validators import FileExtensionValidator, MinLengthValidator
from django.db import models

from .storage import SupabaseStorage


class Tag(models.Model):
    tag_name = models.CharField(max_length=30, unique=True)

    def __str__(self):
        return self.tag_name


class Artwork(models.Model):
    # CASCADE: if a user is deleted, their artworks go with them
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='artworks')
    title = models.CharField(max_length=100, validators=[MinLengthValidator(3)])
    description = models.TextField(blank=True)
    image = models.ImageField(
        upload_to='artworks/',
        storage=SupabaseStorage(),
        validators=[FileExtensionValidator(['jpg', 'jpeg', 'png'])],
    )
    is_seeking_feedback = models.BooleanField(default=False)
    feedback_question = models.CharField(max_length=255, blank=True)
    tags = models.ManyToManyField(Tag, blank=True, related_name='artworks')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class Critique(models.Model):
    # CASCADE: deleting an artwork also deletes its critiques (BR-11)
    artwork = models.ForeignKey(Artwork, on_delete=models.CASCADE, related_name='critiques')
    critic = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='critiques_given')
    content = models.TextField(validators=[MinLengthValidator(10)])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('artwork', 'critic')

    def __str__(self):
        return f'{self.critic} on {self.artwork}'