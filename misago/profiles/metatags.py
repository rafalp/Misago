from typing import TYPE_CHECKING

from django.http import HttpRequest
from django.utils.translation import pgettext

from ..metatags.metatag import MetaTag
from ..metatags.robots import robots_noindex_follow_metatag
from .hooks import get_user_profile_metatags_hook

if TYPE_CHECKING:
    from ..users.models import User


def get_user_profile_metatags(
    request: HttpRequest, user: "User", title: str
) -> dict[str, MetaTag]:
    return get_user_profile_metatags_hook(
        _get_user_profile_metatags_action, request, user, title
    )


def _get_user_profile_metatags_action(
    request: HttpRequest, user: "User", title: str
) -> dict[str, MetaTag]:
    metatags = {
        "title": MetaTag(
            property="og:title",
            content=user.username,
        ),
        "description": MetaTag(
            property="og:description",
            content=pgettext(
                "user profile metatag", "See %(user)s's profile on %(forum)s"
            )
            % {"user": user.username, "forum": request.settings.forum_name},
        ),
        "url": MetaTag(
            property="og:url",
            content=request.build_absolute_uri(request.path),
        ),
        "robots": robots_noindex_follow_metatag,
    }

    if user.avatars:
        user_avatar = user.avatars[0]
        metatags.update(
            {
                "image": MetaTag(
                    property="og:image",
                    content=request.build_absolute_uri(user_avatar["url"]),
                ),
                "image:alt": MetaTag(
                    property="og:image:alt",
                    content=(
                        pgettext("user profile metatag", "%(user)s's avatar")
                        % {"user": user.username}
                    ),
                ),
                "image:width": MetaTag(
                    property="og:image:width",
                    content=user_avatar["size"],
                ),
                "image:height": MetaTag(
                    property="og:image:height",
                    content=user_avatar["size"],
                ),
            },
        )

    return metatags
