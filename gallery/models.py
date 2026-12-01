from django.conf import settings
from django.db import models


class Tag(models.Model):
    tag_name = models.CharField(max_length=30, unique=True)

    def __str__(self):
        return self.tag_name


class Artwork(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='artworks')
    title = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='artworks/')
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
    artwork = models.ForeignKey(Artwork, on_delete=models.CASCADE, related_name='critiques')
    critic = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='critiques_given')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('artwork', 'critic')

    def __str__(self):
        return f'{self.critic} on {self.artwork}'
