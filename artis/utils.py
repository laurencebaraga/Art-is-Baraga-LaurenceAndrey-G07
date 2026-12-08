from django.utils.http import url_has_allowed_host_and_scheme


def safe_next(request, fallback):
    """Go back to the page the user came from, but never to another website."""
    next_url = request.POST.get('next', '')
    if next_url and url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return next_url
    return fallback