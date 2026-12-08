import io
import random

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils.text import slugify
from PIL import Image, ImageDraw

from accounts.models import Follow
from gallery.models import Artwork, Comment, Critique, Like, Tag

User = get_user_model()

DEMO_PASSWORD = 'ArtisDemo2026!'

ARTISTS = [
    ('testartist', 'Test', 'Artist', 'Digital painting'),
    ('mika', 'Mika', 'Santos', 'Digital illustration'),
    ('theo', 'Theo', 'Cruz', 'Ink and watercolor'),
    ('lia', 'Lia', 'Reyes', 'Character design'),
]

# owner, title, description, tags, feedback question ('' means not seeking feedback)
ARTWORKS = [
    ('mika', 'Somewhere, a little slower', 'Soft palette study of a hillside cottage.',
     ['landscape', 'digital'], 'Does the lighting feel warm enough?'),
    ('mika', 'Let it bloom', 'Spring flowers, painted in layers.', ['flowers', 'digital'], ''),
    ('theo', 'Little things, big feelings', 'Ink sketches of everyday objects.',
     ['ink', 'watercolor'], 'Is the line weight consistent?'),
    ('theo', 'Rainy window', 'A quiet mood piece.', ['watercolor', 'mood'], ''),
    ('lia', 'Captain of the night market', 'Character concept for a story.',
     ['character', 'digital'], 'Does the silhouette read clearly?'),
    ('lia', 'Tiny dragon study', 'Quick sketch of a pocket-sized dragon.', ['character', 'sketch'], ''),
    ('testartist', 'Morning commute', 'Urban sketch done on the train.',
     ['sketch', 'urban'], 'Which part feels the weakest?'),
    ('testartist', 'Paper boats', 'Watercolor practice.', ['watercolor'], ''),
]

CRITIQUES = [
    'The color palette feels calm and cohesive. I would try warmer highlights to add depth.',
    'Nice composition. The focal point is clear, but the background could use more contrast.',
    'I like the line work here. A bit more variation in line weight would add energy.',
]
COMMENTS = ['Love this one!', 'The colors are so soft.', 'Great mood, keep going!']
FOLLOWS = [('testartist', 'mika'), ('testartist', 'theo'), ('mika', 'testartist'),
           ('theo', 'lia'), ('lia', 'mika')]


def make_image(seed):
    """Abstract placeholder art so the demo gallery has pictures."""
    rng = random.Random(seed)
    size = 900
    top = tuple(rng.randint(30, 255) for _ in range(3))
    bottom = tuple(rng.randint(30, 255) for _ in range(3))
    image = Image.new('RGB', (size, size), top)
    draw = ImageDraw.Draw(image)
    for y in range(size):
        t = y / size
        color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        draw.line([(0, y), (size, y)], fill=color)
    for _ in range(10):
        x, y, r = rng.randint(0, size), rng.randint(0, size), rng.randint(40, 200)
        shade = tuple(rng.randint(60, 255) for _ in range(3))
        draw.ellipse([x - r, y - r, x + r, y + r], fill=shade)
    buffer = io.BytesIO()
    image.save(buffer, 'JPEG', quality=85)
    return buffer.getvalue()


class Command(BaseCommand):
    help = 'Create demo accounts and sample artworks (safe to run more than once).'

    def handle(self, *args, **options):
        admin, created = User.objects.get_or_create(
            username='testadmin',
            defaults={
                'email': 'testadmin@artis.test', 'first_name': 'Test', 'last_name': 'Admin',
                'is_staff': True, 'is_superuser': True, 'role': 'ADMIN',
            },
        )
        if created:
            admin.set_password(DEMO_PASSWORD)
            admin.save()

        users = {}
        for username, first, last, style in ARTISTS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': '%s@artis.test' % username, 'first_name': first,
                    'last_name': last, 'art_style': style, 'role': 'ARTIST',
                },
            )
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save()
            users[username] = user

        artworks = []
        for owner, title, description, tags, question in ARTWORKS:
            artwork = Artwork.objects.filter(user=users[owner], title=title).first()
            if artwork is None:
                artwork = Artwork(
                    user=users[owner], title=title, description=description,
                    is_seeking_feedback=bool(question), feedback_question=question,
                )
                artwork.image.save(
                    '%s.jpg' % slugify(title), ContentFile(make_image(title)), save=False)
                artwork.save()
            artwork.tags.set([Tag.objects.get_or_create(tag_name=name)[0] for name in tags])
            artworks.append(artwork)

        artists = list(users.values())
        for i, artwork in enumerate(artworks):
            if artwork.is_seeking_feedback:
                critics = [u for u in artists if u != artwork.user][:2]
                for j, critic in enumerate(critics):
                    Critique.objects.get_or_create(
                        artwork=artwork, critic=critic,
                        defaults={'content': CRITIQUES[(i + j) % len(CRITIQUES)]},
                    )
            for j, person in enumerate(artists):
                if person == artwork.user:
                    continue
                if (i + j) % 2 == 0:
                    Like.objects.get_or_create(user=person, artwork=artwork)
                if (i + j) % 3 == 0:
                    Comment.objects.get_or_create(
                        artwork=artwork, user=person, content=COMMENTS[(i + j) % len(COMMENTS)])

        for follower, followed in FOLLOWS:
            Follow.objects.get_or_create(follower=users[follower], followed=users[followed])

        self.stdout.write(self.style.SUCCESS('Demo data ready.'))
        self.stdout.write('Admin:  testadmin  / %s' % DEMO_PASSWORD)
        self.stdout.write('Artist: testartist / %s' % DEMO_PASSWORD)