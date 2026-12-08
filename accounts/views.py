from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from artis.utils import safe_next
from dashboard.views import role_required
from .forms import ProfileForm, RegisterForm
from gallery.models import Artwork, liked_ids_for
from .models import Follow, following_ids_for
from .stats import profile_stats

User = get_user_model()

def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = RegisterForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            messages.success(request, 'Account created! You can now log in.')
            return redirect('login')
        messages.error(request, 'Please fix the errors below.')
    return render(request, 'accounts/register.html', {'form': form})


@login_required
def profile_view(request):
    return render(request, 'accounts/profile.html', {'stats': profile_stats(request.user)})


@login_required
def profile_edit(request):
    form = ProfileForm(request.POST or None, request.FILES or None,
                       instance=request.user)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated.')
            return redirect('profile')
        messages.error(request, 'Please fix the errors below.')
    return render(request, 'accounts/profile_edit.html', {'form': form})

@login_required
def public_profile(request, username):
    person = get_object_or_404(User, username=username, role='ARTIST')
    if person == request.user:
        return redirect('profile')
    return render(request, 'accounts/public_profile.html', {
        'person': person,
        'stats': profile_stats(person),
        'artworks': Artwork.objects.for_feed().filter(user=person),
        'liked_ids': liked_ids_for(request.user),
        'following_ids': following_ids_for(request.user),
    })

@role_required('ARTIST')
@require_POST
def follow_toggle(request, pk):
    target = get_object_or_404(User, pk=pk, role='ARTIST')
    if target == request.user:
        messages.error(request, 'You cannot follow yourself.')
    else:
        follow, created = Follow.objects.get_or_create(follower=request.user, followed=target)
        if created:
            messages.success(request, f'You are now following @{target.username}.')
        else:
            follow.delete()
            messages.success(request, f'You unfollowed @{target.username}.')
    return redirect(safe_next(request, reverse('gallery')))