from datetime import timedelta

from django.utils import timezone

from ...permissions.enums import CanSeeUserStatuses
from ...users.bans import ban_user
from ..online import get_or_create_user_online
from ..status import UserStatus, get_user_status, get_user_statuses


def test_get_user_status_returns_online_user_status(
    cache_versions, dynamic_settings, user_permissions, other_user
):
    user_online, _ = get_or_create_user_online(other_user)
    status = get_user_status(
        other_user, cache_versions, dynamic_settings, user_permissions
    )

    assert status == UserStatus(
        is_banned=False,
        is_online=True,
        is_offline=False,
        is_online_hidden=False,
        is_offline_hidden=False,
        last_seen_at=user_online.last_seen_at,
        ban_expires_at=None,
    )


def test_get_user_statuses_returns_online_user_status(
    cache_versions, dynamic_settings, user_permissions, other_user
):
    user_online, _ = get_or_create_user_online(other_user)
    statuses = get_user_statuses(
        [other_user], cache_versions, dynamic_settings, user_permissions
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=False,
            is_online=True,
            is_offline=False,
            is_online_hidden=False,
            is_offline_hidden=False,
            last_seen_at=user_online.last_seen_at,
            ban_expires_at=None,
        )
    }


def test_get_user_statuses_returns_offline_user_status(
    cache_versions, dynamic_settings, user_permissions, other_user
):
    user_online, _ = get_or_create_user_online(other_user)
    user_online.last_seen_at -= timedelta(minutes=17)
    user_online.save()

    statuses = get_user_statuses(
        [other_user], cache_versions, dynamic_settings, user_permissions
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=False,
            is_online=False,
            is_offline=True,
            is_online_hidden=False,
            is_offline_hidden=False,
            last_seen_at=user_online.last_seen_at,
            ban_expires_at=None,
        )
    }


def test_get_user_statuses_returns_offline_user_without_online_record_status(
    cache_versions, dynamic_settings, user_permissions, other_user
):
    statuses = get_user_statuses(
        [other_user], cache_versions, dynamic_settings, user_permissions
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=False,
            is_online=False,
            is_offline=True,
            is_online_hidden=False,
            is_offline_hidden=False,
            last_seen_at=None,
            ban_expires_at=None,
        )
    }


def test_get_user_statuses_returns_online_user_status_without_permission(
    user_permissions_factory, cache_versions, dynamic_settings, user, other_user
):
    user.group.can_see_user_statuses = CanSeeUserStatuses.NO
    user.group.save()

    user_permissions = user_permissions_factory(user)

    user_online, _ = get_or_create_user_online(other_user)
    statuses = get_user_statuses(
        [other_user], cache_versions, dynamic_settings, user_permissions
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=False,
            is_online=False,
            is_offline=True,
            is_online_hidden=False,
            is_offline_hidden=False,
            last_seen_at=None,
            ban_expires_at=None,
        )
    }


def test_get_user_statuses_returns_offline_user_status_without_permission(
    user_permissions_factory, cache_versions, dynamic_settings, user, other_user
):
    user.group.can_see_user_statuses = CanSeeUserStatuses.NO
    user.group.save()

    user_permissions = user_permissions_factory(user)

    user_online, _ = get_or_create_user_online(other_user)
    user_online.last_seen_at -= timedelta(minutes=17)
    user_online.save()

    statuses = get_user_statuses(
        [other_user], cache_versions, dynamic_settings, user_permissions
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=False,
            is_online=False,
            is_offline=True,
            is_online_hidden=False,
            is_offline_hidden=False,
            last_seen_at=None,
            ban_expires_at=None,
        )
    }


def test_get_user_statuses_returns_offline_user_without_online_record_status_without_permission(
    user_permissions_factory, cache_versions, dynamic_settings, user, other_user
):
    user.group.can_see_user_statuses = CanSeeUserStatuses.NO
    user.group.save()

    user_permissions = user_permissions_factory(user)

    statuses = get_user_statuses(
        [other_user], cache_versions, dynamic_settings, user_permissions
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=False,
            is_online=False,
            is_offline=True,
            is_online_hidden=False,
            is_offline_hidden=False,
            last_seen_at=None,
            ban_expires_at=None,
        )
    }


def test_get_user_statuses_returns_hidden_online_user_status_with_permission(
    cache_versions, dynamic_settings, moderator_permissions, other_user
):
    other_user.is_hiding_presence = True
    other_user.save()

    user_online, _ = get_or_create_user_online(other_user)

    statuses = get_user_statuses(
        [other_user], cache_versions, dynamic_settings, moderator_permissions
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=False,
            is_online=False,
            is_offline=False,
            is_online_hidden=True,
            is_offline_hidden=False,
            last_seen_at=user_online.last_seen_at,
            ban_expires_at=None,
        )
    }


def test_get_user_statuses_returns_hidden_offline_user_status_with_permission(
    cache_versions, dynamic_settings, moderator_permissions, other_user
):
    other_user.is_hiding_presence = True
    other_user.save()

    user_online, _ = get_or_create_user_online(other_user)
    user_online.last_seen_at -= timedelta(minutes=17)
    user_online.save()

    statuses = get_user_statuses(
        [other_user], cache_versions, dynamic_settings, moderator_permissions
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=False,
            is_online=False,
            is_offline=False,
            is_online_hidden=False,
            is_offline_hidden=True,
            last_seen_at=user_online.last_seen_at,
            ban_expires_at=None,
        )
    }


def test_get_user_statuses_returns_hidden_offline_user_without_online_record_status_with_permission(
    cache_versions, dynamic_settings, moderator_permissions, other_user
):
    other_user.is_hiding_presence = True
    other_user.save()

    statuses = get_user_statuses(
        [other_user], cache_versions, dynamic_settings, moderator_permissions
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=False,
            is_online=False,
            is_offline=False,
            is_online_hidden=False,
            is_offline_hidden=True,
            last_seen_at=None,
            ban_expires_at=None,
        )
    }


def test_get_user_statuses_returns_hidden_online_user_status_without_permission(
    cache_versions, dynamic_settings, user_permissions, other_user
):
    other_user.is_hiding_presence = True
    other_user.save()

    get_or_create_user_online(other_user)

    statuses = get_user_statuses(
        [other_user], cache_versions, dynamic_settings, user_permissions
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=False,
            is_online=False,
            is_offline=True,
            is_online_hidden=False,
            is_offline_hidden=False,
            last_seen_at=None,
            ban_expires_at=None,
        )
    }


def test_get_user_statuses_returns_hidden_offline_user_status_without_permission(
    cache_versions, dynamic_settings, user_permissions, other_user
):
    other_user.is_hiding_presence = True
    other_user.save()

    user_online, _ = get_or_create_user_online(other_user)
    user_online.last_seen_at -= timedelta(minutes=17)
    user_online.save()

    statuses = get_user_statuses(
        [other_user], cache_versions, dynamic_settings, user_permissions
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=False,
            is_online=False,
            is_offline=True,
            is_online_hidden=False,
            is_offline_hidden=False,
            last_seen_at=None,
            ban_expires_at=None,
        )
    }


def test_get_user_statuses_returns_hidden_offline_user_without_online_record_status_without_permission(
    cache_versions, dynamic_settings, user_permissions, other_user
):
    other_user.is_hiding_presence = True
    other_user.save()

    statuses = get_user_statuses(
        [other_user], cache_versions, dynamic_settings, user_permissions
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=False,
            is_online=False,
            is_offline=True,
            is_online_hidden=False,
            is_offline_hidden=False,
            last_seen_at=None,
            ban_expires_at=None,
        )
    }


def test_get_user_statuses_returns_banned_offline_user_status(
    cache_versions, dynamic_settings, user_permissions, other_user
):
    ban_user(other_user)

    statuses = get_user_statuses(
        [other_user], cache_versions, dynamic_settings, user_permissions
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=True,
            is_online=False,
            is_offline=True,
            is_online_hidden=False,
            is_offline_hidden=False,
            last_seen_at=None,
            ban_expires_at=None,
        )
    }


def test_get_user_statuses_returns_banned_offline_user_status_with_online_record(
    cache_versions, dynamic_settings, user_permissions, other_user
):
    ban_user(other_user)
    get_or_create_user_online(other_user)

    statuses = get_user_statuses(
        [other_user], cache_versions, dynamic_settings, user_permissions
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=True,
            is_online=False,
            is_offline=True,
            is_online_hidden=False,
            is_offline_hidden=False,
            last_seen_at=None,
            ban_expires_at=None,
        )
    }


def test_get_user_statuses_returns_not_expired_banned_offline_user_status(
    cache_versions, dynamic_settings, user_permissions, other_user
):
    ban = ban_user(other_user, length={"minutes": 15})

    statuses = get_user_statuses(
        [other_user], cache_versions, dynamic_settings, user_permissions
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=True,
            is_online=False,
            is_offline=True,
            is_online_hidden=False,
            is_offline_hidden=False,
            last_seen_at=None,
            ban_expires_at=ban.expires_on,
        )
    }


def test_get_user_statuses_returns_not_expired_banned_offline_user_status_with_online_record(
    cache_versions, dynamic_settings, user_permissions, other_user
):
    ban = ban_user(other_user, length={"minutes": 15})
    get_or_create_user_online(other_user)

    statuses = get_user_statuses(
        [other_user], cache_versions, dynamic_settings, user_permissions
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=True,
            is_online=False,
            is_offline=True,
            is_online_hidden=False,
            is_offline_hidden=False,
            last_seen_at=None,
            ban_expires_at=ban.expires_on,
        )
    }


def test_get_user_statuses_returns_online_user_status_with_expired_ban(
    cache_versions, dynamic_settings, user_permissions, other_user
):
    ban_user(other_user, expires_on=timezone.now())
    user_online, _ = get_or_create_user_online(other_user)

    statuses = get_user_statuses(
        [other_user], cache_versions, dynamic_settings, user_permissions
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=False,
            is_online=True,
            is_offline=False,
            is_online_hidden=False,
            is_offline_hidden=False,
            last_seen_at=user_online.last_seen_at,
            ban_expires_at=None,
        )
    }


def test_get_user_statuses_returns_offline_user_status_with_expired_ban(
    cache_versions, dynamic_settings, user_permissions, other_user
):
    ban_user(other_user, expires_on=timezone.now())

    user_online, _ = get_or_create_user_online(other_user)
    user_online.last_seen_at -= timedelta(minutes=17)
    user_online.save()

    statuses = get_user_statuses(
        [other_user], cache_versions, dynamic_settings, user_permissions
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=False,
            is_online=False,
            is_offline=True,
            is_online_hidden=False,
            is_offline_hidden=False,
            last_seen_at=user_online.last_seen_at,
            ban_expires_at=None,
        )
    }


def test_get_user_statuses_returns_offline_user_without_online_record_status_with_expired_ban(
    cache_versions, dynamic_settings, user_permissions, other_user
):
    ban_user(other_user, expires_on=timezone.now())

    statuses = get_user_statuses(
        [other_user], cache_versions, dynamic_settings, user_permissions
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=False,
            is_online=False,
            is_offline=True,
            is_online_hidden=False,
            is_offline_hidden=False,
            last_seen_at=None,
            ban_expires_at=None,
        )
    }


def test_get_user_statuses_returns_banned_only_offline_user_status(
    cache_versions, dynamic_settings, user_permissions, other_user
):
    ban_user(other_user)

    statuses = get_user_statuses(
        [other_user],
        cache_versions,
        dynamic_settings,
        user_permissions,
        bans_only=True,
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=True,
            is_online=False,
            is_offline=True,
            is_online_hidden=False,
            is_offline_hidden=False,
            last_seen_at=None,
            ban_expires_at=None,
        )
    }


def test_get_user_statuses_returns_banned_only_offline_user_status_with_online_record(
    cache_versions, dynamic_settings, user_permissions, other_user
):
    ban_user(other_user)
    get_or_create_user_online(other_user)

    statuses = get_user_statuses(
        [other_user],
        cache_versions,
        dynamic_settings,
        user_permissions,
        bans_only=True,
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=True,
            is_online=False,
            is_offline=True,
            is_online_hidden=False,
            is_offline_hidden=False,
            last_seen_at=None,
            ban_expires_at=None,
        )
    }


def test_get_user_statuses_returns_not_expired_banned_only_offline_user_status(
    cache_versions, dynamic_settings, user_permissions, other_user
):
    ban = ban_user(other_user, length={"minutes": 15})

    statuses = get_user_statuses(
        [other_user],
        cache_versions,
        dynamic_settings,
        user_permissions,
        bans_only=True,
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=True,
            is_online=False,
            is_offline=True,
            is_online_hidden=False,
            is_offline_hidden=False,
            last_seen_at=None,
            ban_expires_at=ban.expires_on,
        )
    }


def test_get_user_statuses_returns_not_expired_banned_only_offline_user_status_with_online_record(
    cache_versions, dynamic_settings, user_permissions, other_user
):
    ban = ban_user(other_user, length={"minutes": 15})
    get_or_create_user_online(other_user)

    statuses = get_user_statuses(
        [other_user],
        cache_versions,
        dynamic_settings,
        user_permissions,
        bans_only=True,
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=True,
            is_online=False,
            is_offline=True,
            is_online_hidden=False,
            is_offline_hidden=False,
            last_seen_at=None,
            ban_expires_at=ban.expires_on,
        )
    }


def test_get_user_statuses_returns_expired_banned_only_offline_user_status(
    cache_versions, dynamic_settings, user_permissions, other_user
):
    ban_user(other_user, expires_on=timezone.now())

    statuses = get_user_statuses(
        [other_user],
        cache_versions,
        dynamic_settings,
        user_permissions,
        bans_only=True,
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=False,
            is_online=False,
            is_offline=True,
            is_online_hidden=False,
            is_offline_hidden=False,
            last_seen_at=None,
            ban_expires_at=None,
        )
    }


def test_get_user_statuses_returns_expired_banned_only_offline_user_status_with_online_record(
    cache_versions, dynamic_settings, user_permissions, other_user
):
    ban_user(other_user, expires_on=timezone.now())
    get_or_create_user_online(other_user)

    statuses = get_user_statuses(
        [other_user],
        cache_versions,
        dynamic_settings,
        user_permissions,
        bans_only=True,
    )

    assert statuses == {
        other_user.id: UserStatus(
            is_banned=False,
            is_online=False,
            is_offline=True,
            is_online_hidden=False,
            is_offline_hidden=False,
            last_seen_at=None,
            ban_expires_at=None,
        )
    }
