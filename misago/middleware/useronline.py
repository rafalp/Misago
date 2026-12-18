from ..userstatus.online import get_or_create_user_online, update_user_online


def user_online_middleware(get_response):
    def middleware(request):
        user = None
        user_online = None

        if request.user.is_authenticated:
            user = request.user
            user_online = get_or_create_user_online(user)

        response = get_response(request)

        if user and user_online:
            if request.user.is_anonymous:
                user.last_login = user_online.last_seen_at
                user.save(update_fields=["last_login"])
            else:
                update_user_online(
                    user_online,
                    interval=request.settings.user_online_update_interval,
                )

        return response

    return middleware
