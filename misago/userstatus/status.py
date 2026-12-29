from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Iterable

from django.utils import timezone

from ..conf.dynamicsettings import DynamicSettings
from ..permissions.profiles import can_see_user_status
from ..permissions.proxy import UserPermissionsProxy
from ..users.bans import get_user_ban
from ..users.models import Ban, BanCache
from .models import UserOnline

if TYPE_CHECKING:
    from ..users.models import User


@dataclass(frozen=True)
class UserStatus:
    is_banned: bool
    is_online: bool | None
    is_offline: bool | None
    is_online_hidden: bool | None
    is_offline_hidden: bool | None

    last_seen_at: datetime | None
    ban_expires_at: datetime | None


def get_user_status(
    user: "User",
    cache_versions: dict[str, str],
    settings: DynamicSettings,
    user_permissions: UserPermissionsProxy,
) -> UserStatus:
    statuses = get_user_statuses([user], cache_versions, settings, user_permissions)
    return statuses[user.id]


def get_user_statuses(
    users: Iterable["User"],
    cache_versions: dict[str, str],
    settings: DynamicSettings,
    user_permissions: UserPermissionsProxy,
    *,
    bans_only: bool = False,
) -> dict[int, UserStatus]:
    statuses: dict[int, UserStatus] = {}

    users = list(users)
    if not users:
        return statuses

    online_timeout = settings.user_online_timeout * 60

    now = timezone.now()
    bans = _get_users_bans(users, cache_versions)

    if bans_only:
        last_seen: dict[int, datetime] = {}
    else:
        last_seen = _get_users_last_seen(
            [user for user in users if user.id not in bans]
        )

    for user in users:
        user_ban = bans.get(user.id)

        if can_see_user_status(user_permissions, user):
            is_hidden = user.is_hiding_presence
            user_last_seen = last_seen.get(user.id)
            if user_last_seen:
                is_online = (now - user_last_seen).total_seconds() <= online_timeout
            else:
                is_online = False
        else:
            is_hidden = False
            user_last_seen = user.last_seen_at
            is_online = False

        statuses[user.id] = UserStatus(
            is_banned=bool(user_ban),
            is_online=is_online if not is_hidden else False,
            is_offline=not is_online if not is_hidden else False,
            is_online_hidden=is_online if is_hidden else False,
            is_offline_hidden=not is_online if is_hidden else False,
            last_seen_at=user_last_seen,
            ban_expires_at=user_ban.expires_on if user_ban else None,
        )

    return statuses


def _get_users_bans(
    users: list["User"], cache_versions: dict[str, str]
) -> dict[int, Ban | None]:
    bans: dict[int, Ban | None] = {}
    cache_hits: set[int] = set()

    queryset = BanCache.objects.select_related("ban").filter(user__in=users)

    for ban_cache in queryset:
        if ban_cache.is_valid(cache_versions):
            cache_hits.add(ban_cache.user_id)

            if user_ban := ban_cache.ban:
                bans[ban_cache.user_id] = user_ban

    for user in users:
        if user.id not in cache_hits:
            if user_ban := get_user_ban(user, cache_versions):
                bans[user.id] = user_ban

    return bans


def _get_users_last_seen(users: list["User"]) -> dict[int, datetime]:
    if not users:
        return {}

    queryset = UserOnline.objects.filter(user__in=users).values_list(
        "user_id", "last_seen_at"
    )

    return {user_id: last_seen_at for user_id, last_seen_at in queryset}
