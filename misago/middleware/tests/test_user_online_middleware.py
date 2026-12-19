from unittest.mock import Mock

from ...userstatus.models import UserOnline
from ..useronline import user_online_middleware


def test_user_online_middleware_handles_anonymous_user(rf, anonymous_user):
    request = rf.get("/")
    request.user = anonymous_user

    middleware = user_online_middleware(Mock())
    middleware(request)


def test_user_online_middleware_handles_user_without_online_record(
    rf, dynamic_settings, user
):
    request = rf.get("/")
    request.settings = dynamic_settings
    request.user = user

    middleware = user_online_middleware(Mock())
    middleware(request)

    UserOnline.objects.get(user=user)


def test_user_online_middleware_handles_user_with_online_record(
    rf, dynamic_settings, user
):
    UserOnline.objects.create(user=user)

    request = rf.get("/")
    request.settings = dynamic_settings
    request.user = user

    middleware = user_online_middleware(Mock())
    middleware(request)


def test_user_online_middleware_updates_user_last_login_on_logout(
    rf, dynamic_settings, anonymous_user, user
):
    UserOnline.objects.create(user=user)

    last_login = user.last_login

    request = rf.get("/")
    request.settings = dynamic_settings
    request.user = user

    def logout(request, *args, **kwargs):
        request.user = anonymous_user
        return request

    middleware = user_online_middleware(logout)
    middleware(request)

    user.refresh_from_db()
    assert user.last_login > last_login
