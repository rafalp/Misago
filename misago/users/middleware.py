from django.contrib.auth import logout
from django.utils.deprecation import MiddlewareMixin

from .bans import get_request_ip_ban, get_user_ban
from .models import AnonymousUser


class RealIPMiddleware(MiddlewareMixin):
    def process_request(self, request):
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            request.user_ip = x_forwarded_for.split(",")[0]
        else:
            request.user_ip = request.META.get("REMOTE_ADDR")


class UserMiddleware(MiddlewareMixin):
    def process_request(self, request):
        if request.user.is_anonymous:
            request.user = AnonymousUser()
        elif not request.user.is_misago_admin:
            if get_request_ip_ban(request) or get_user_ban(
                request.user, request.cache_versions
            ):
                logout(request)
                request.user = AnonymousUser()
