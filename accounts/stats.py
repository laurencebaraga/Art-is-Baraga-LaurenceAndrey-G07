from gallery.models import Artwork, Critique

from .models import Follow


def profile_stats(person):
    """Counts shown on a profile (BR-08)."""
    return {
        'artworks': Artwork.objects.filter(user=person).count(),
        'followers': Follow.objects.filter(followed=person).count(),
        'following': Follow.objects.filter(follower=person).count(),
        'critiques_given': Critique.objects.filter(critic=person).count(),
        'critiques_received': Critique.objects.filter(artwork__user=person).count(),
    }