from typing import TYPE_CHECKING

from django.http import HttpRequest
from django.utils.translation import npgettext, pgettext

from ..metadata import DatetimeMetadata, NumberMetadata, TextMetadata
from ..userstatus.status import get_user_status
from .hooks import get_profile_header_data_hook

if TYPE_CHECKING:
    from ..users.models import User


def get_profile_header_data(request: HttpRequest, user: "User") -> dict:
    return get_profile_header_data_hook(_get_profile_header_data_action, request, user)


def _get_profile_header_data_action(request: HttpRequest, user: "User") -> dict:
    group = request.groups[user.group_id]

    user_status = get_user_status(
        user,
        request.cache_versions,
        request.settings,
        request.user_permissions,
    )

    meta = []

    if user.title or group.user_title or group.is_public:
        meta.append(
            TextMetadata(
                id="user-title",
                text=user.title or group.translated_user_title() or group.name,
                icon=group.icon or "tabler/users.svg",
                url=group.get_absolute_url(),
                attrs={"style": f"--color: {group.color};"} if group.color else None,
            )
        )

    if not user.is_active:
        meta.append(
            TextMetadata(
                id="user-deactivated",
                text=pgettext("user profile deactivated meta", "Deactivated"),
                icon="tabler/ban.svg",
            )
        )

    if user_status.is_banned:
        if user_status.ban_expires_at:
            meta.append(
                DatetimeMetadata(
                    id="user-banned",
                    text=pgettext(
                        "user profile banned meta", "Banned until %(datetime)s"
                    ),
                    datetime=user_status.ban_expires_at,
                    icon="tabler/lock.svg",
                )
            )

        else:
            meta.append(
                TextMetadata(
                    id="user-banned",
                    text=pgettext("user profile banned meta", "Banned"),
                    icon="tabler/lock.svg",
                )
            )

    if user.last_seen_at or user_status.last_seen_at:
        if user.last_seen_at and user_status.last_seen_at:
            last_seen_at = max(user.last_seen_at, user_status.last_seen_at)
        else:
            last_seen_at = user.last_seen_at or user_status.last_seen_at

        if user_status.is_offline:
            meta.append(
                DatetimeMetadata(
                    id="user-last-seen",
                    text=pgettext("user profile last seen meta", "Seen: %(datetime)s"),
                    datetime=last_seen_at,
                    icon="tabler/eye.svg",
                )
            )
        elif user_status.is_offline_hidden:
            meta.append(
                DatetimeMetadata(
                    id="user-last-seen",
                    text=pgettext(
                        "user profile last seen meta",
                        "Last seen: %(datetime)s (hidden)",
                    ),
                    datetime=last_seen_at,
                    icon="tabler/eye.svg",
                )
            )

    if user.last_posted_at:
        meta.append(
            DatetimeMetadata(
                id="user-last-post",
                text=pgettext("user profile joined meta", "Last post: %(datetime)s"),
                datetime=user.last_posted_at,
                icon="tabler/messages.svg",
            )
        )

    meta.append(
        DatetimeMetadata(
            id="user-joined",
            text=pgettext("user profile joined meta", "Joined: %(datetime)s"),
            datetime=user.joined_on,
            icon="tabler/calendar-event-filled.svg",
        )
    )

    stats = []
    if user.threads:
        stats.append(
            NumberMetadata(
                id="user-threads",
                text=npgettext(
                    "user profile threads meta",
                    "%(number)s thread",
                    "%(number)s threads",
                    user.threads,
                ),
                number=user.threads,
            )
        )

    if user.posts:
        stats.append(
            NumberMetadata(
                id="user-posts",
                text=npgettext(
                    "user profile posts meta",
                    "%(number)s post",
                    "%(number)s posts",
                    user.posts,
                ),
                number=user.posts,
            )
        )

    if user.following:
        stats.append(
            NumberMetadata(
                id="user-following",
                text=npgettext(
                    "user profile following meta",
                    "%(number)s following",
                    "%(number)s following",
                    user.following,
                ),
                number=user.following,
            )
        )

    if user.followers:
        stats.append(
            NumberMetadata(
                id="user-followers",
                text=npgettext(
                    "user profile followers meta",
                    "%(number)s follower",
                    "%(number)s followers",
                    user.followers,
                ),
                number=user.followers,
            )
        )

    return {
        "id": "profile-header",
        "template_name": "misago/profile/header.html",
        "profile": user,
        "group": group,
        "status": user_status,
        "meta": {
            "id": "profile-meta",
            "template_name": "misago/meta.html",
            "items": meta,
        },
        "stats": {
            "id": "profile-stats",
            "template_name": "misago/meta.html",
            "items": stats,
        },
    }
