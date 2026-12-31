from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from ...permissions.enums import CanSeeUserStatuses, PermissionValue
from ...test import assert_contains, assert_not_contains
from ...users.bans import ban_user
from ...userstatus.online import get_or_create_user_online

USER_PROFILE_VIEWS = (
    "misago:user",
    "misago:user-about",
    "misago:user-posts",
    "misago:user-threads",
    "misago:user-likes",
    "misago:user-following",
    "misago:user-followers",
)

USER_PROFILE_PAGES = USER_PROFILE_VIEWS[1:]


@pytest.mark.parametrize("link_name", USER_PROFILE_VIEWS)
def test_profile_view_returns_error_404_for_not_found_user(
    user_client, other_user, link_name
):
    response = user_client.get(
        reverse(
            link_name, kwargs={"user_id": other_user.id * 10, "slug": other_user.slug}
        )
    )
    assert response.status_code == 404


@pytest.mark.parametrize("link_name", USER_PROFILE_VIEWS)
def test_profile_view_returns_error_403_for_user_without_permission(
    user_client, members_group, other_user, link_name
):
    members_group.can_see_profiles = PermissionValue.NO
    members_group.save()

    response = user_client.get(
        reverse(link_name, kwargs={"user_id": other_user.id, "slug": other_user.slug})
    )
    assert response.status_code == 403


@pytest.mark.parametrize("link_name", USER_PROFILE_VIEWS)
def test_profile_view_shows_user_without_permission_own_profile(
    user_client, members_group, user, link_name
):
    members_group.can_see_profiles = PermissionValue.NO
    members_group.save()

    response = user_client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )
    assert response.status_code == 301 if link_name == "misago:user" else 200


@pytest.mark.parametrize("link_name", USER_PROFILE_VIEWS)
def test_profile_view_returns_error_404_for_inactive_user(
    user_client, inactive_user, link_name
):
    response = user_client.get(
        reverse(
            link_name, kwargs={"user_id": inactive_user.id, "slug": inactive_user.slug}
        )
    )
    assert response.status_code == 404


@pytest.mark.parametrize("link_name", USER_PROFILE_VIEWS)
def test_profile_view_shows_inactive_profile_to_admin(
    admin_client, inactive_user, link_name
):
    response = admin_client.get(
        reverse(
            link_name, kwargs={"user_id": inactive_user.id, "slug": inactive_user.slug}
        )
    )
    assert response.status_code == 301 if link_name == "misago:user" else 200


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_shows_deactivated_flag_on_inactive_profile(
    admin_client, inactive_user, link_name
):
    response = admin_client.get(
        reverse(
            link_name, kwargs={"user_id": inactive_user.id, "slug": inactive_user.slug}
        )
    )

    assert response.status_code == 200
    assert_contains(response, inactive_user.username)
    assert_contains(response, "Deactivated")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_shows_online_user_status(client, user, link_name):
    get_or_create_user_online(user)

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_not_contains(response, "Banned")
    assert_contains(response, "Online")
    assert_not_contains(response, "Online (hidden)")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_shows_recently_online_user_status(client, user, link_name):
    user_online, _ = get_or_create_user_online(user)
    user_online.last_seen_at -= timedelta(minutes=35)
    user_online.save()

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_not_contains(response, "Banned")
    assert_not_contains(response, "Online")
    assert_not_contains(response, "Online (hidden)")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_shows_offline_user_status(client, user, link_name):
    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_not_contains(response, "Banned")
    assert_not_contains(response, "Online")
    assert_not_contains(response, "Online (hidden)")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_shows_online_user_status_to_user_with_not_hidden_permission(
    client, guests_group, user, link_name
):
    guests_group.can_see_user_statuses = CanSeeUserStatuses.NOT_HIDDEN
    guests_group.save()

    get_or_create_user_online(user)

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_not_contains(response, "Banned")
    assert_contains(response, "Online")
    assert_not_contains(response, "Online (hidden)")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_doesnt_show_online_user_status_to_user_without_permission(
    client, guests_group, user, link_name
):
    guests_group.can_see_user_statuses = CanSeeUserStatuses.NO
    guests_group.save()

    get_or_create_user_online(user)

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_not_contains(response, "Banned")
    assert_not_contains(response, "Online")
    assert_not_contains(response, "Online (hidden)")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_shows_online_hidden_user_status_to_user_with_always_permission(
    client, guests_group, user, link_name
):
    guests_group.can_see_user_statuses = CanSeeUserStatuses.ALWAYS
    guests_group.save()

    get_or_create_user_online(user)

    user.is_hiding_presence = True
    user.save()

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_not_contains(response, "Banned")
    assert_contains(response, "Online")
    assert_contains(response, "Online (hidden)")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_doesnt_show_online_hidden_user_status_to_user_with_not_hidden_permission(
    client, guests_group, user, link_name
):
    guests_group.can_see_user_statuses = CanSeeUserStatuses.NOT_HIDDEN
    guests_group.save()

    get_or_create_user_online(user)

    user.is_hiding_presence = True
    user.save()

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_not_contains(response, "Banned")
    assert_not_contains(response, "Online")
    assert_not_contains(response, "Online (hidden)")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_doesnt_show_online_hidden_user_status_to_user_without_permission(
    client, guests_group, user, link_name
):
    guests_group.can_see_user_statuses = CanSeeUserStatuses.NO
    guests_group.save()

    get_or_create_user_online(user)

    user.is_hiding_presence = True
    user.save()

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_not_contains(response, "Banned")
    assert_not_contains(response, "Online")
    assert_not_contains(response, "Online (hidden)")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
@pytest.mark.parametrize("permission", CanSeeUserStatuses)
@pytest.mark.parametrize("is_hiding_presence", (True, False))
@pytest.mark.parametrize("is_online", (True, False))
def test_profile_view_shows_perma_banned_user_status(
    client, guests_group, user, link_name, permission, is_hiding_presence, is_online
):
    guests_group.can_see_user_statuses = permission
    guests_group.save()

    ban_user(user)

    if is_online:
        get_or_create_user_online(user)

    user.is_hiding_presence = is_hiding_presence
    user.save()

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_contains(response, "Banned")
    assert_not_contains(response, "Online")
    assert_not_contains(response, "Online (hidden)")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
@pytest.mark.parametrize("permission", CanSeeUserStatuses)
@pytest.mark.parametrize("is_hiding_presence", (True, False))
@pytest.mark.parametrize("is_online", (True, False))
def test_profile_view_shows_temp_banned_user_status(
    client, guests_group, user, link_name, permission, is_hiding_presence, is_online
):
    guests_group.can_see_user_statuses = permission
    guests_group.save()

    ban_user(user, length={"hours": 3})

    if is_online:
        get_or_create_user_online(user)

    user.is_hiding_presence = is_hiding_presence
    user.save()

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_contains(response, "Banned")
    assert_not_contains(response, "Online")
    assert_not_contains(response, "Online (hidden)")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
@pytest.mark.parametrize("permission", CanSeeUserStatuses)
def test_profile_view_doesnt_show_expired_ban_user_status(
    client, guests_group, user, link_name, permission
):
    guests_group.can_see_user_statuses = permission
    guests_group.save()

    ban_user(user, expires_on=timezone.now() - timedelta(minutes=5))

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_not_contains(response, "Banned")
    assert_not_contains(response, "Online")
    assert_not_contains(response, "Online (hidden)")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_doesnt_show_user_title(client, members_group, user, link_name):
    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_not_contains(response, "meta-item-user-title")
    assert_not_contains(response, members_group.name)


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_shows_user_title(client, members_group, user, link_name):
    user.title = "Test Account"
    user.save()

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_contains(response, "meta-item-user-title")
    assert_contains(response, "Test Account")
    assert_not_contains(response, members_group.name)


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_shows_user_group_title(client, members_group, user, link_name):
    members_group.user_title = "Test Account"
    members_group.save()

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_contains(response, "meta-item-user-title")
    assert_contains(response, "Test Account")
    assert_not_contains(response, members_group.name)


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_shows_user_title_before_group_title(
    client, members_group, user, link_name
):
    user.title = "Test Account"
    user.save()

    members_group.user_title = "Test Members"
    members_group.save()

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_contains(response, "meta-item-user-title")
    assert_contains(response, "Test Account")
    assert_not_contains(response, "Test Members")
    assert_not_contains(response, members_group.name)


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_shows_user_public_group_name(
    client, members_group, user, link_name
):
    members_group.is_hidden = False
    members_group.save()

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_contains(response, "meta-item-user-title")
    assert_contains(response, members_group.name)


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_shows_custom_group_icon(client, members_group, user, link_name):
    members_group.user_title = "Test Account"
    members_group.icon = "tabler/shield.svg"
    members_group.save()

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_contains(response, "Test Account")
    assert_contains(response, "meta-item-user-title")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_doesnt_show_never_online_user_last_seen(client, user, link_name):
    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_not_contains(response, "Online")
    assert_not_contains(response, "Seen:")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_doesnt_show_online_user_last_seen(client, user, link_name):
    get_or_create_user_online(user)

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_contains(response, "Online")
    assert_not_contains(response, "Seen:")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_shows_recently_online_user_last_seen(client, user, link_name):
    user_online, _ = get_or_create_user_online(user)
    user_online.last_seen_at -= timedelta(minutes=30)
    user_online.save()

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_not_contains(response, "Online")
    assert_contains(response, "Seen:")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_shows_offline_user_last_seen(client, user, link_name):
    user.last_seen_at = timezone.now() - timedelta(minutes=30)
    user.save()

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_not_contains(response, "Online")
    assert_contains(response, "Seen:")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_shows_banned_user_last_seen(client, user, link_name):
    user.last_seen_at = timezone.now() - timedelta(minutes=30)
    user.save()

    ban_user(user)

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_contains(response, "Banned")
    assert_not_contains(response, "Online")
    assert_contains(response, "Seen:")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_shows_banned_online_user_last_seen(client, user, link_name):
    get_or_create_user_online(user)

    user.last_seen_at = timezone.now() - timedelta(minutes=30)
    user.save()

    ban_user(user)

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_contains(response, "Banned")
    assert_not_contains(response, "Online")
    assert_contains(response, "Seen:")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_shows_user_last_post(client, user, link_name):
    user.last_posted_at = timezone.now() - timedelta(minutes=30)
    user.save()

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_contains(response, "Last post:")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_doesnt_show_user_last_post_if_they_dont_have_it(
    client, user, link_name
):
    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_not_contains(response, "Last post:")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_shows_user_join_date(client, user, link_name):
    user.last_posted_at = timezone.now() - timedelta(minutes=30)
    user.save()

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_contains(response, "Joined:")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_doesnt_show_user_stats_if_they_are_empty(client, user, link_name):
    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_not_contains(response, "meta-item-user-threads")
    assert_not_contains(response, "meta-item-user-posts")
    assert_not_contains(response, "meta-item-user-following")
    assert_not_contains(response, "meta-item-user-followers")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_shows_user_threads_stat(client, user, link_name):
    user.threads = 5
    user.save()

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_contains(response, "meta-item-user-threads")
    assert_not_contains(response, "meta-item-user-posts")
    assert_not_contains(response, "meta-item-user-following")
    assert_not_contains(response, "meta-item-user-followers")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_shows_user_posts_stat(client, user, link_name):
    user.posts = 5
    user.save()

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_not_contains(response, "meta-item-user-threads")
    assert_contains(response, "meta-item-user-posts")
    assert_not_contains(response, "meta-item-user-following")
    assert_not_contains(response, "meta-item-user-followers")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_shows_user_following_stat(client, user, link_name):
    user.following = 5
    user.save()

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_not_contains(response, "meta-item-user-threads")
    assert_not_contains(response, "meta-item-user-posts")
    assert_contains(response, "meta-item-user-following")
    assert_not_contains(response, "meta-item-user-followers")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_shows_user_followers_stat(client, user, link_name):
    user.followers = 5
    user.save()

    response = client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )

    assert response.status_code == 200
    assert_contains(response, user.username)
    assert_not_contains(response, "meta-item-user-threads")
    assert_not_contains(response, "meta-item-user-posts")
    assert_not_contains(response, "meta-item-user-following")
    assert_contains(response, "meta-item-user-followers")


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_returns_response_to_owner(user_client, user, link_name):
    response = user_client.get(
        reverse(link_name, kwargs={"user_id": user.id, "slug": user.slug})
    )
    assert response.status_code == 200


@pytest.mark.parametrize("link_name", USER_PROFILE_PAGES)
def test_profile_view_returns_response_to_other_user(
    user_client, other_user, link_name
):
    response = user_client.get(
        reverse(link_name, kwargs={"user_id": other_user.id, "slug": other_user.slug})
    )
    assert response.status_code == 200
