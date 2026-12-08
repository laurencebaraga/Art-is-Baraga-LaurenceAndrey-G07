from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from dashboard.views import role_required
from .models import Artwork, Critique, Comment, Like, liked_ids_for
from .forms import ArtworkForm, CritiqueForm, CommentForm


@login_required
def gallery_list(request):
    artworks = Artwork.objects.for_feed()
    return render(request, 'gallery/gallery_list.html', {
        'artworks': artworks,
        'liked_ids': liked_ids_for(request.user),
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



def safe_next(request, fallback):
    """Go back to the page the user came from, but never to another website."""
    next_url = request.POST.get('next', '')
    if next_url and url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return next_url
    return fallback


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