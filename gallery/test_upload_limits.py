from types import SimpleNamespace

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from .forms import ArtworkForm, MAX_ARTWORK_IMAGE_SIZE


class ArtworkUploadLimitTests(SimpleTestCase):
    def setUp(self):
        self.form = ArtworkForm()

    def test_accepts_image_at_30_mb_limit(self):
        image = SimpleNamespace(content_type='image/png', size=MAX_ARTWORK_IMAGE_SIZE)
        self.form.cleaned_data = {'image': image}

        self.assertIs(self.form.clean_image(), image)

    def test_rejects_image_above_30_mb_limit(self):
        image = SimpleNamespace(content_type='image/png', size=MAX_ARTWORK_IMAGE_SIZE + 1)
        self.form.cleaned_data = {'image': image}

        with self.assertRaisesMessage(ValidationError, '30 MB or smaller'):
            self.form.clean_image()
