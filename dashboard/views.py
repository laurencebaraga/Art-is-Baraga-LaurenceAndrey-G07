from functools import wraps
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from gallery.models import Artwork, liked_ids_for
from accounts.models import Follow, following_ids_for

def role_required(role):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapper(request, *args, **kwargs):
            if request.user.role != role:
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return wrapper
    return decorator


@login_required
def dashboard_redirect(request):
    if request.user.role == 'ADMIN':
        return redirect('admin_dashboard')
    return redirect('artist_dashboard')


@role_required('ADMIN')
def admin_dashboard(request):
    return render(request, 'dashboard/admin_dashboard.html', {'artwork_count': Artwork.objects.count()})


@role_required('ARTIST')
def artist_dashboard(request):
    tab = request.GET.get('tab', 'for-you')
    if tab not in ('for-you', 'following'):
        tab = 'for-you'
    artworks = Artwork.objects.for_feed()
    if tab == 'following':
        followed = Follow.objects.filter(follower=request.user).values('followed_id')
        artworks = artworks.filter(user_id__in=followed)
    return render(request, 'dashboard/artist_dashboard.html', {
        'my_count': request.user.artworks.count(),
        'recent_artworks': artworks[:10],
        'tab': tab,
        'liked_ids': liked_ids_for(request.user),
        'following_ids': following_ids_for(request.user),
    })