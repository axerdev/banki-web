import hashlib
from datetime import timedelta
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model
from django.db.models import F
from django.utils import timezone
from .models import LoginThrottle

class EmailOrUsernameBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        User = get_user_model()
        if username and '@' in username:
            matches = list(User.objects.filter(email__iexact=username)[:2])
            if len(matches) == 1:
                username = matches[0].username
        return super().authenticate(request, username=username, password=password, **kwargs)

def throttle_keys(request):
    # Az X-Forwarded-For fejlécet nem használjuk: közvetlen kliens hamisíthatja.
    # Waitress a megbízható localhost proxytól kapott IP-t állítja REMOTE_ADDR-be.
    return [hashlib.sha256(v.encode()).hexdigest() for v in (
        'ip:' + request.META.get('REMOTE_ADDR', ''),
        'user:' + request.POST.get('username', '').strip().casefold()[:254])]

def is_locked(request):
    cutoff = timezone.now() - timedelta(minutes=15)
    return LoginThrottle.objects.filter(key__in=throttle_keys(request), count__gte=5, since__gt=cutoff).exists()

def failed_login(request):
    now = timezone.now()
    for key in throttle_keys(request):
        obj, _ = LoginThrottle.objects.get_or_create(key=key)
        if obj.since < now - timedelta(minutes=15):
            LoginThrottle.objects.filter(pk=obj.pk).update(count=1, since=now)
        else:
            LoginThrottle.objects.filter(pk=obj.pk).update(count=F('count')+1)

class HeadersMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
    def __call__(self, request):
        response = self.get_response(request)
        response.setdefault('Content-Security-Policy', (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; "
            "worker-src 'self' blob:; object-src 'none'; frame-ancestors 'none'; "
            "base-uri 'self'; form-action 'self'"))
        response['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
        from django.conf import settings
        if request.path.startswith('/' + settings.ADMIN_PATH + '/'):
            response['Cache-Control'] = 'no-store, private'
            response['X-Robots-Tag'] = 'noindex, nofollow'
        return response
