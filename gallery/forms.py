from django import forms
from .models import Artwork, Tag, Critique, Comment

MAX_ARTWORK_IMAGE_SIZE = 30 * 1024 * 1024


class ArtworkForm(forms.ModelForm):
    tags_input = forms.CharField(
        required=False,
        max_length=200,
        label='Tags',
        help_text='Optional. Separate with commas, e.g. digital, traditional',
    )

    class Meta:
        model = Artwork
        fields = ('title', 'description', 'image', 'is_seeking_feedback', 'feedback_question')
        labels = {'is_seeking_feedback': 'Looking for feedback'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            names = [t.tag_name for t in self.instance.tags.all()]
            self.fields['tags_input'].initial = ', '.join(names)

    def clean_title(self):
        title = self.cleaned_data['title'].strip()
        if len(title) < 3:
            raise forms.ValidationError('Title must be at least 3 characters.')
        return title

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if image and hasattr(image, 'content_type'):
            if image.content_type not in ('image/jpeg', 'image/png'):
                raise forms.ValidationError('Only JPG and PNG images are allowed.')
            if image.size > MAX_ARTWORK_IMAGE_SIZE:
                raise forms.ValidationError('Image must be 30 MB or smaller.')
        return image

    def clean_tags_input(self):
        raw = self.cleaned_data.get('tags_input', '')
        names = []
        for part in raw.split(','):
            name = part.strip().lower()
            if not name:
                continue
            if len(name) > 30:
                raise forms.ValidationError('Each tag must be 30 characters or less.')
            if name not in names:
                names.append(name)
        return names

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('feedback_question') and not cleaned.get('is_seeking_feedback'):
            self.add_error('feedback_question', "Tick 'Looking for feedback' to add a question.")
        return cleaned

    def save_tags(self, artwork):
        tags = []
        for name in self.cleaned_data['tags_input']:
            tag, created = Tag.objects.get_or_create(tag_name=name)
            tags.append(tag)
        artwork.tags.set(tags)



class CritiqueForm(forms.ModelForm):
    class Meta:
        model = Critique
        fields = ('content',)
        labels = {'content': 'Your critique'}

    def clean_content(self):
        content = self.cleaned_data['content'].strip()
        if len(content) < 10:
            raise forms.ValidationError('Critique must be at least 10 characters.')
        return content



class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ('content',)
        labels = {'content': 'Add a comment'}
        widgets = {'content': forms.Textarea(attrs={'rows': 3})}

    def clean_content(self):
        content = self.cleaned_data['content'].strip()
        if len(content) < 2:
            raise forms.ValidationError('Comment must be at least 2 characters.')
        return content