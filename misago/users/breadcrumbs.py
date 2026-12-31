from typing import TYPE_CHECKING

from django.http import HttpRequest
from django.urls import reverse
from django.utils.translation import pgettext

from .hooks import get_user_breadcrumbs_hook

if TYPE_CHECKING:
    from .models import User


def get_user_breadcrumbs(
    request: HttpRequest, user: "User", include_user: bool = False
) -> dict:
    return get_user_breadcrumbs_hook(
        _get_user_breadcrumbs_action, request, user, include_user
    )


def _get_user_breadcrumbs_action(
    request: HttpRequest, user: "User", include_user: bool = False
) -> dict:
    items = [
        {
            "type": "index",
            "label": pgettext("breadcrumb", "Home"),
            "url": reverse("misago:index"),
        },
        {
            "type": "users",
            "label": pgettext("breadcrumb", "Users"),
            "url": reverse("misago:users"),
        },
    ]

    group = request.groups[user.group_id]
    if group.is_page:
        items.append(
            {
                "type": "group",
                "label": group.name,
                "url": "/todo",
            }
        )

    if include_user:
        items.append(
            {
                "type": "user",
                "label": user.username,
                "url": reverse(
                    "misago:user",
                    kwargs={"user_id": user.id, "slug": user.slug},
                ),
            }
        )

    return {
        "id": "breadcrumbs",
        "template_name": "misago/breadcrumbs/user.html",
        "items": items,
    }
