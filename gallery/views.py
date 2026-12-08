from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.views.decorators.http import require_POST
from dashboard.views import role_required
from .models import Artwork, Critique, Comment, Like, Tag, liked_ids_for
from artis.utils import safe_next
from accounts.models import following_ids_for
from urllib.parse import urlencode
from django.db.models import Count
from .forms import ArtworkForm, CommentForm, CritiqueForm

@login_required
def gallery_list(request):
    filters = {
        'q': request.GET.get('q', '').strip()[:100],
        'tag': request.GET.get('tag', '').strip().lstrip('#').lower()[:30],
        'artist': request.GET.get('artist', '').strip().lstrip('@')[:150],
        'feedback': '1' if request.GET.get('feedback') == '1' else '',
    }
    artworks = Artwork.objects.for_feed().search(
        query=filters['q'],
        tag=filters['tag'],
        artist=filters['artist'],
        feedback_only=bool(filters['feedback']),
    )

    def url_without(key):
        rest = {k: v for k, v in filters.items() if v and k != key}
        return '%s?%s' % (request.path, urlencode(rest)) if rest else request.path

    chips = []
    if filters['q']:
        chips.append({'label': '"%s"' % filters['q'], 'remove_url': url_without('q')})
    if filters['tag']:
        chips.append({'label': '#' + filters['tag'], 'remove_url': url_without('tag')})
    if filters['artist']:
        chips.append({'label': '@' + filters['artist'], 'remove_url': url_without('artist')})
    if filters['feedback']:
        chips.append({'label': 'Looking for feedback', 'remove_url': url_without('feedback')})

    popular_tags = (
        Tag.objects.annotate(uses=Count('artworks'))
        .filter(uses__gt=0)
        .order_by('-uses', 'tag_name')[:8]
    )
    return render(request, 'gallery/gallery_list.html', {
        'artworks': artworks,
        'filters': filters,
        'chips': chips,
        'popular_tags': popular_tags,
        'liked_ids': liked_ids_for(request.user),
        'following_ids': following_ids_for(request.user),
    })


@login_required
def artwork_detail(request, pk):
    artwork = get_object_or_404(Artwork.objects.for_feed(), pk=pk)
    critiques = artwork.critiques.select_related('critic')
    already = critiques.filter(critic=request.user).exists()
    can_critique = (
        request.user.role == 'ARTIST'
        and artwork.user != request.user
        and artwork.is_seeking_feedback
        and not already
    )
    return render(request, 'gallery/artwork_detail.html', {
        'artwork': artwork,
        'critiques': critiques,
        'can_critique': can_critique,
        'form': CritiqueForm(),
        'comments': artwork.comments.select_related('user'),
        'comment_form': CommentForm(),
        'liked_ids': liked_ids_for(request.user),
        'following_ids': following_ids_for(request.user),
    })


@role_required('ARTIST')
def my_artworks(request):
    artworks = Artwork.objects.for_feed().filter(user=request.user)
    return render(request, 'gallery/my_artworks.html', {
        'artworks': artworks,
        'liked_ids': liked_ids_for(request.user),
    })

@role_required('ARTIST')
def artwork_create(request):
    form = ArtworkForm(request.POST or None, request.FILES or None)
    if request.method == 'POST':
        if form.is_valid():
            with transaction.atomic():
                artwork = form.save(commit=False)
                artwork.user = request.user
                artwork.save()
                form.save_tags(artwork)
            messages.success(request, 'Artwork uploaded.')
            return redirect('artwork_detail', pk=artwork.pk)
        messages.error(request, 'Please fix the errors below.')
    return render(request, 'gallery/artwork_form.html', {'form': form, 'title': 'Upload Artwork'})


@role_required('ARTIST')
def artwork_update(request, pk):
    artwork = get_object_or_404(Artwork, pk=pk, user=request.user)
    form = ArtworkForm(request.POST or None, request.FILES or None, instance=artwork)
    if request.method == 'POST':
        if form.is_valid():
            with transaction.atomic():
                artwork = form.save()
                form.save_tags(artwork)
            messages.success(request, 'Artwork updated.')
            return redirect('artwork_detail', pk=artwork.pk)
        messages.error(request, 'Please fix the errors below.')
    return render(request, 'gallery/artwork_form.html', {'form': form, 'title': 'Edit Artwork'})


@role_required('ARTIST')
def artwork_delete(request, pk):
    artwork = get_object_or_404(Artwork, pk=pk, user=request.user)
    if request.method == 'POST':
        artwork.delete()
        messages.success(request, 'Artwork deleted.')
        return redirect('my_artworks')
    return render(request, 'gallery/artwork_confirm_delete.html', {'artwork': artwork})



@role_required('ARTIST')
def critique_create(request, pk):
    artwork = get_object_or_404(Artwork, pk=pk)
    if request.method == 'POST':
        if artwork.user == request.user:
            messages.error(request, 'You cannot critique your own artwork.')
        elif not artwork.is_seeking_feedback:
            messages.error(request, 'This artwork is not looking for feedback.')
        elif Critique.objects.filter(artwork=artwork, critic=request.user).exists():
            messages.error(request, 'You already critiqued this artwork. You can edit your critique instead.')
        else:
            form = CritiqueForm(request.POST)
            if form.is_valid():
                critique = form.save(commit=False)
                critique.artwork = artwork
                critique.critic = request.user
                try:
                    with transaction.atomic():
                        critique.save()
                    messages.success(request, 'Critique posted.')
                except IntegrityError:
                    messages.error(request, 'You already critiqued this artwork.')
            else:
                messages.error(request, 'Please write at least 10 characters.')
    return redirect('artwork_detail', pk=pk)


@role_required('ARTIST')
def critique_update(request, pk):
    critique = get_object_or_404(Critique, pk=pk, critic=request.user)
    form = CritiqueForm(request.POST or None, instance=critique)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            messages.success(request, 'Critique updated.')
            return redirect('artwork_detail', pk=critique.artwork_id)
        messages.error(request, 'Please write at least 10 characters.')
    return render(request, 'gallery/critique_form.html', {'form': form, 'critique': critique})


@role_required('ARTIST')
def critique_delete(request, pk):
    critique = get_object_or_404(Critique, pk=pk, critic=request.user)
    artwork_id = critique.artwork_id
    if request.method == 'POST':
        critique.delete()
        messages.success(request, 'Critique deleted.')
    return redirect('artwork_detail', pk=artwork_id)

@login_required
@require_POST
def like_toggle(request, pk):
    artwork = get_object_or_404(Artwork, pk=pk)
    like, created = Like.objects.get_or_create(user=request.user, artwork=artwork)
    if not created:
        like.delete()
    return redirect(safe_next(request, reverse('artwork_detail', args=[pk])))


@login_required
@require_POST
def comment_create(request, pk):
    artwork = get_object_or_404(Artwork, pk=pk)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.artwork = artwork
        comment.user = request.user
        comment.save()
        messages.success(request, 'Comment posted.')
    else:
        messages.error(request, 'Please write between 2 and 500 characters.')
    return redirect('artwork_detail', pk=pk)


@login_required
def comment_update(request, pk):
    comment = get_object_or_404(Comment, pk=pk, user=request.user)
    form = CommentForm(request.POST or None, instance=comment)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            messages.success(request, 'Comment updated.')
            return redirect('artwork_detail', pk=comment.artwork_id)
        messages.error(request, 'Please write between 2 and 500 characters.')
    return render(request, 'gallery/comment_form.html', {'form': form, 'comment': comment})


@login_required
@require_POST
def comment_delete(request, pk):
    comment = get_object_or_404(Comment, pk=pk, user=request.user)
    artwork_id = comment.artwork_id
    comment.delete()
    messages.success(request, 'Comment deleted.')
    return redirect('artwork_detail', pk=artwork_id)