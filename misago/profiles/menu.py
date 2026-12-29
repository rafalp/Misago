from typing import TYPE_CHECKING

from django.http import HttpRequest
from django.urls import reverse
from django.utils.translation import pgettext

from ..menus.item import MenuItem
from .hooks import get_user_profile_menu_hook

if TYPE_CHECKING:
    from ..users.models import User


def get_user_profile_menu(request: HttpRequest, user: "User") -> dict:
    return get_user_profile_menu_hook(_get_user_profile_menu_action, request, user)


def _get_user_profile_menu_action(request: HttpRequest, user: "User") -> dict:
    return {
        "id": "user-profile-menu",
        "template_name": "misago/profile/menu.html",
        "items": _get_user_profile_menu_items(request, user),
    }


def _get_user_profile_menu_items(request: HttpRequest, user: "User") -> list[MenuItem]:
    current_view_name = request.resolver_match.view_name
    url_kwargs = {"user_id": user.id, "slug": user.slug}

    return [
        MenuItem(
            id="about",
            text=pgettext("user profile menu item", "About"),
            url=reverse("misago:user-about", kwargs=url_kwargs),
            active=current_view_name == "misago:user-about",
        ),
        MenuItem(
            id="posts",
            text=pgettext("user profile menu item", "Posts"),
            url=reverse("misago:user-posts", kwargs=url_kwargs),
            active=current_view_name == "misago:user-posts",
        ),
        MenuItem(
            id="threads",
            text=pgettext("user profile menu item", "Threads"),
            url=reverse("misago:user-threads", kwargs=url_kwargs),
            active=current_view_name == "misago:user-threads",
        ),
        MenuItem(
            id="likes",
            text=pgettext("user profile menu item", "Likes"),
            url=reverse("misago:user-likes", kwargs=url_kwargs),
            active=current_view_name == "misago:user-likes",
        ),
        MenuItem(
            id="following",
            text=pgettext("user profile menu item", "Following"),
            url=reverse("misago:user-following", kwargs=url_kwargs),
            active=current_view_name == "misago:user-following",
        ),
        MenuItem(
            id="followers",
            text=pgettext("user profile menu item", "Followers"),
            url=reverse("misago:user-followers", kwargs=url_kwargs),
            active=current_view_name == "misago:user-followers",
        ),
    ]
