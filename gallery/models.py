from django.conf import settings
from django.core.validators import FileExtensionValidator, MinLengthValidator
from django.db import models
from django.db.models import Count, Q

from .storage import SupabaseStorage


class Tag(models.Model):
    tag_name = models.CharField(max_length=30, unique=True)

    def __str__(self):
        return self.tag_name


class ArtworkQuerySet(models.QuerySet):
    def for_feed(self):
        """Load the user, tags, and like/comment counts without extra queries per card."""
        return (
            self.select_related('user')
            .prefetch_related('tags')
            .annotate(
                like_count=Count('likes', distinct=True),
                comment_count=Count('comments', distinct=True),
            )
        )
    
    def search(self, query='', tag='', artist='', feedback_only=False):
        """Filter by free text, exact tag, artist username and feedback status."""
        qs = self
        query = (query or '').strip()
        tag = (tag or '').strip().lstrip('#').lower()
        artist = (artist or '').strip().lstrip('@')
        through = self.model.tags.through

        if query:
            tagged = through.objects.filter(
                tag__tag_name__icontains=query.lstrip('#')
            ).values('artwork_id')
            qs = qs.filter(
                Q(title__icontains=query)
                | Q(description__icontains=query)
                | Q(user__username__icontains=query)
                | Q(pk__in=tagged)
            )
        if tag:
            qs = qs.filter(
                pk__in=through.objects.filter(tag__tag_name=tag).values('artwork_id')
            )
        if artist:
            qs = qs.filter(user__username__iexact=artist)
        if feedback_only:
            qs = qs.filter(is_seeking_feedback=True)
        return qs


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

    objects = ArtworkQuerySet.as_manager()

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


class Comment(models.Model):
    # CASCADE: deleting an artwork also deletes its comments (BR-11)
    artwork = models.ForeignKey(Artwork, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='comments')
    content = models.CharField(max_length=500, validators=[MinLengthValidator(2)])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f'{self.user} on {self.artwork}'


class Like(models.Model):
    # CASCADE: deleting an artwork also deletes its likes (BR-11)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='likes')
    artwork = models.ForeignKey(Artwork, on_delete=models.CASCADE, related_name='likes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # BR-07: one like per user per post
        constraints = [
            models.UniqueConstraint(fields=['user', 'artwork'], name='unique_like_per_user_per_artwork'),
        ]

    def __str__(self):
        return f'{self.user} likes {self.artwork}'


def liked_ids_for(user):
    """IDs of the artworks this user has liked (used to fill the heart icons)."""
    return set(Like.objects.filter(user=user).values_list('artwork_id', flat=True))