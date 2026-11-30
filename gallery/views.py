from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from dashboard.views import role_required
from .models import Artwork
from .forms import ArtworkForm


@login_required
def gallery_list(request):
    artworks = Artwork.objects.select_related('user').prefetch_related('tags')
    return render(request, 'gallery/gallery_list.html', {'artworks': artworks})


@login_required
def artwork_detail(request, pk):
    artwork = get_object_or_404(Artwork, pk=pk)
    return render(request, 'gallery/artwork_detail.html', {'artwork': artwork})


@role_required('ARTIST')
def my_artworks(request):
    artworks = Artwork.objects.filter(user=request.user).prefetch_related('tags')
    return render(request, 'gallery/my_artworks.html', {'artworks': artworks})


@role_required('ARTIST')
def artwork_create(request):
    form = ArtworkForm(request.POST or None, request.FILES or None)
    if request.method == 'POST':
        if form.is_valid():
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
