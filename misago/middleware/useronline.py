from ..userstatus.online import (
    cleanup_user_online,
    get_or_create_user_online,
    update_user_online,
)


def user_online_middleware(get_response):
    def middleware(request):
        user = None
        user_online = None

        if request.user.is_authenticated:
            user = request.user
            user_online, created = get_or_create_user_online(user)
            if not created:
                update_user_online(
                    user_online,
                    interval=request.settings.user_online_update_interval,
                )

        response = get_response(request)

        if user and user_online and request.user.is_anonymous:
            user.last_login = user_online.last_seen_at
            user.save(update_fields=["last_login"])

        return response

    return middleware
