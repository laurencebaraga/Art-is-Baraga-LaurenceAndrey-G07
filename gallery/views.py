from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from dashboard.views import role_required
from .models import Artwork, Critique
from .forms import ArtworkForm, CritiqueForm
from django.db import IntegrityError, transaction


@login_required
def gallery_list(request):
    artworks = Artwork.objects.select_related('user').prefetch_related('tags')
    return render(request, 'gallery/gallery_list.html', {'artworks': artworks})


@login_required
def artwork_detail(request, pk):
    artwork = get_object_or_404(Artwork, pk=pk)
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
    })


@role_required('ARTIST')
def my_artworks(request):
    artworks = Artwork.objects.filter(user=request.user).prefetch_related('tags')
    return render(request, 'gallery/my_artworks.html', {'artworks': artworks})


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
