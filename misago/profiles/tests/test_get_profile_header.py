from datetime import timedelta
from unittest.mock import ANY

import pytest
from django.utils import timezone

from ...users.bans import ban_user
from ...users.groupsproxy import GroupsProxy
from ...userstatus.online import get_or_create_user_online
from ..header import get_profile_header


@pytest.fixture
def request_factory(rf, user_permissions_factory, cache_versions, dynamic_settings):
    def factory(user):
        request = rf.get("/")
        request.cache_versions = cache_versions
        request.settings = dynamic_settings
        request.groups = GroupsProxy(cache_versions)
        request.user = user
        request.user_permissions = user_permissions_factory(user)
        return request

    return factory


def test_get_profile_header_returns_profile_header_component(
    request_factory, anonymous_user, user
):
    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    assert data == {
        "id": "profile-header",
        "template_name": "misago/profile/header.html",
        "profile": user,
        "group": request.groups[user.group_id],
        "status": ANY,
        "meta": {
            "id": "profile-meta",
            "template_name": "misago/meta.html",
            "items": ANY,
        },
        "stats": {
            "id": "profile-stats",
            "template_name": "misago/meta.html",
            "items": ANY,
        },
    }


def test_get_profile_header_includes_user_status(request_factory, anonymous_user, user):
    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)
    assert data["status"].is_offline


def test_get_profile_header_doesnt_include_user_title_in_meta_by_default(
    request_factory, anonymous_user, user
):
    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)
    assert "user-title" not in [meta.id for meta in data["meta"]["items"]]


def test_get_profile_header_includes_user_title_in_meta_if_user_has_title(
    request_factory, anonymous_user, user
):
    user.title = "Test User"
    user.save()

    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    meta = {meta.id: meta for meta in data["meta"]["items"]}
    assert meta["user-title"].type == "text"
    assert meta["user-title"].text == "Test User"


def test_get_profile_header_includes_user_group_title_in_meta_if_group_has_user_title(
    request_factory, anonymous_user, user, members_group
):
    members_group.user_title = "Test Users"
    members_group.save()

    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    meta = {meta.id: meta for meta in data["meta"]["items"]}
    assert meta["user-title"].type == "text"
    assert meta["user-title"].text == "Test Users"


def test_get_profile_header_includes_user_group_name_in_meta_if_is_public(
    request_factory, anonymous_user, user, members_group
):
    members_group.is_hidden = False
    members_group.save()

    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    meta = {meta.id: meta for meta in data["meta"]["items"]}
    assert meta["user-title"].type == "text"
    assert meta["user-title"].text == members_group.name


def test_get_profile_header_includes_user_title_before_group_title_in_meta(
    request_factory, anonymous_user, user, members_group
):
    user.title = "User Title"
    user.save()

    members_group.user_title = "Group Title"
    members_group.save()

    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    meta = {meta.id: meta for meta in data["meta"]["items"]}
    assert meta["user-title"].type == "text"
    assert meta["user-title"].text == "User Title"


def test_get_profile_header_sets_group_icon_in_meta(
    request_factory, anonymous_user, user, members_group
):
    members_group.icon = "tabler/shield.svg"
    members_group.is_hidden = False
    members_group.save()

    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    meta = {meta.id: meta for meta in data["meta"]["items"]}
    assert meta["user-title"].type == "text"
    assert meta["user-title"].icon == "tabler/shield.svg"


def test_get_profile_header_sets_default_icon_in_meta_if_group_has_no_icon(
    request_factory, anonymous_user, user, members_group
):
    members_group.is_hidden = False
    members_group.save()

    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    meta = {meta.id: meta for meta in data["meta"]["items"]}
    assert meta["user-title"].type == "text"
    assert meta["user-title"].icon == "tabler/users.svg"


def test_get_profile_header_sets_group_color_in_meta_if_group_has_color(
    request_factory, anonymous_user, user, members_group
):
    members_group.color = "#336699"
    members_group.is_hidden = False
    members_group.save()

    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    meta = {meta.id: meta for meta in data["meta"]["items"]}
    assert meta["user-title"].type == "text"
    assert meta["user-title"].attrs == {"style": "--color: #336699;"}


def test_get_profile_header_sets_group_url_in_meta_if_group_has_user_list(
    request_factory, anonymous_user, user, members_group
):
    members_group.is_page = True
    members_group.is_hidden = False
    members_group.save()

    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    meta = {meta.id: meta for meta in data["meta"]["items"]}
    assert meta["user-title"].type == "text"
    assert meta["user-title"].url == f"/todo-group-url/{members_group.id}/"


def test_get_profile_header_doesnt_set_group_url_in_meta_if_group_doesnt_have_user_list(
    request_factory, anonymous_user, user, members_group
):
    members_group.is_hidden = False
    members_group.save()

    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    meta = {meta.id: meta for meta in data["meta"]["items"]}
    assert meta["user-title"].type == "text"
    assert meta["user-title"].url is None


def test_get_profile_header_includes_deactivated_flag_in_meta_if_user_is_deactivated(
    request_factory, anonymous_user, inactive_user
):
    request = request_factory(anonymous_user)

    data = get_profile_header(request, inactive_user)
    assert "user-deactivated" in [meta.id for meta in data["meta"]["items"]]


def test_get_profile_header_doesnt_include_deactivated_flag_in_meta_if_user_is_active(
    request_factory, anonymous_user, user
):
    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)
    assert "user-deactivated" not in [meta.id for meta in data["meta"]["items"]]


def test_get_profile_header_includes_banned_flag_in_meta_if_user_is_perma_banned(
    request_factory, anonymous_user, user
):
    ban = ban_user(user)

    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    meta = {meta.id: meta for meta in data["meta"]["items"]}
    assert meta["user-banned"].type == "text"


def test_get_profile_header_includes_banned_flag_in_meta_if_user_is_temp_banned(
    request_factory, anonymous_user, user
):
    ban = ban_user(user, length={"hours": 4})

    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    meta = {meta.id: meta for meta in data["meta"]["items"]}
    assert meta["user-banned"].type == "datetime"
    assert meta["user-banned"].datetime == ban.expires_on


def test_get_profile_header_doesnt_include_banned_flag_in_meta_if_user_ban_expired(
    request_factory, anonymous_user, user
):
    ban_user(user, expires_on=timezone.now())

    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)
    assert "user-banned" not in [meta.id for meta in data["meta"]["items"]]


def test_get_profile_header_doesnt_include_banned_flag_in_meta_if_user_is_not_banned(
    request_factory, anonymous_user, user
):
    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)
    assert "user-banned" not in [meta.id for meta in data["meta"]["items"]]


def test_get_profile_header_includes_user_seen_in_meta(
    request_factory, anonymous_user, user
):
    user.last_seen_at = timezone.now() - timedelta(hours=15)
    user.save()

    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    meta = {meta.id: meta for meta in data["meta"]["items"]}
    assert meta["user-last-seen"].type == "datetime"
    assert meta["user-last-seen"].datetime == user.last_seen_at


def test_get_profile_header_includes_user_recently_online_seen_in_meta(
    request_factory, anonymous_user, user
):
    user_online, _ = get_or_create_user_online(user)
    user_online.last_seen_at = timezone.now() - timedelta(hours=15)
    user_online.save()

    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    meta = {meta.id: meta for meta in data["meta"]["items"]}
    assert meta["user-last-seen"].type == "datetime"
    assert meta["user-last-seen"].datetime == user_online.last_seen_at


def test_get_profile_header_includes_user_last_seen_in_meta_if_its_newer_than_user_online_last_seen(
    request_factory, anonymous_user, user
):
    user.last_seen_at = timezone.now() - timedelta(hours=4)
    user.save()

    user_online, _ = get_or_create_user_online(user)
    user_online.last_seen_at = timezone.now() - timedelta(hours=8)
    user_online.save()

    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    meta = {meta.id: meta for meta in data["meta"]["items"]}
    assert meta["user-last-seen"].type == "datetime"
    assert meta["user-last-seen"].datetime == user.last_seen_at


def test_get_profile_header_includes_user_recently_online_seen_in_meta_if_its_newer_than_user_last_seen(
    request_factory, anonymous_user, user
):
    user.last_seen_at = timezone.now() - timedelta(hours=8)
    user.save()

    user_online, _ = get_or_create_user_online(user)
    user_online.last_seen_at = timezone.now() - timedelta(hours=4)
    user_online.save()

    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    meta = {meta.id: meta for meta in data["meta"]["items"]}
    assert meta["user-last-seen"].type == "datetime"
    assert meta["user-last-seen"].datetime == user_online.last_seen_at


def test_get_profile_header_doesnt_include_seen_in_meta_if_user_is_online(
    request_factory, anonymous_user, user
):
    user.last_seen_at = timezone.now() - timedelta(hours=15)
    user.save()

    get_or_create_user_online(user)

    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)
    assert "user-last-seen" not in [meta.id for meta in data["meta"]["items"]]


def test_get_profile_header_doesnt_include_seen_in_meta_if_user_has_no_seen_data(
    request_factory, anonymous_user, user
):
    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)
    assert "user-last-seen" not in [meta.id for meta in data["meta"]["items"]]


def test_get_profile_header_includes_user_last_post_in_meta(
    request_factory, anonymous_user, user
):
    user.last_posted_at = timezone.now() - timedelta(hours=15)
    user.save()

    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    meta = {meta.id: meta for meta in data["meta"]["items"]}
    assert meta["user-last-post"].type == "datetime"
    assert meta["user-last-post"].datetime == user.last_posted_at


def test_get_profile_header_doesnt_include_last_post_in_meta_if_user_has_no_last_post_data(
    request_factory, anonymous_user, user
):
    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)
    assert "user-last-post" not in [meta.id for meta in data["meta"]["items"]]


def test_get_profile_header_includes_user_join_date_in_meta(
    request_factory, anonymous_user, user
):
    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    meta = {meta.id: meta for meta in data["meta"]["items"]}
    assert meta["user-joined"].type == "datetime"
    assert meta["user-joined"].datetime == user.joined_on


def test_get_profile_header_includes_user_join_date_in_meta(
    request_factory, anonymous_user, user
):
    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    meta = {meta.id: meta for meta in data["meta"]["items"]}
    assert meta["user-joined"].type == "datetime"
    assert meta["user-joined"].datetime == user.joined_on


def test_get_profile_header_sets_empty_user_stats_by_default(
    request_factory, anonymous_user, user
):
    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)
    assert len(data["stats"]["items"]) == 0


def test_get_profile_header_sets_user_threads_stat_if_user_has_threads(
    request_factory, anonymous_user, user
):
    user.threads = 21
    user.save()

    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    meta = {meta.id: meta for meta in data["stats"]["items"]}
    assert len(meta) == 1

    assert meta["user-threads"].type == "number"
    assert meta["user-threads"].number == user.threads


def test_get_profile_header_sets_user_posts_stat_if_user_has_posts(
    request_factory, anonymous_user, user
):
    user.posts = 37
    user.save()

    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    meta = {meta.id: meta for meta in data["stats"]["items"]}
    assert len(meta) == 1

    assert meta["user-posts"].type == "number"
    assert meta["user-posts"].number == user.posts


def test_get_profile_header_sets_user_following_stat_if_user_has_following(
    request_factory, anonymous_user, user
):
    user.following = 15
    user.save()

    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    meta = {meta.id: meta for meta in data["stats"]["items"]}
    assert len(meta) == 1

    assert meta["user-following"].type == "number"
    assert meta["user-following"].number == user.following


def test_get_profile_header_sets_user_followers_stat_if_user_has_following(
    request_factory, anonymous_user, user
):
    user.followers = 13
    user.save()

    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    meta = {meta.id: meta for meta in data["stats"]["items"]}
    assert len(meta) == 1

    assert meta["user-followers"].type == "number"
    assert meta["user-followers"].number == user.followers


def test_get_profile_header_sets_all_user_stats(request_factory, anonymous_user, user):
    user.threads = 21
    user.posts = 37
    user.following = 15
    user.followers = 13
    user.save()

    request = request_factory(anonymous_user)

    data = get_profile_header(request, user)

    meta = {meta.id: meta for meta in data["stats"]["items"]}
    assert len(meta) == 4

    assert meta["user-threads"].type == "number"
    assert meta["user-threads"].number == user.threads
    assert meta["user-posts"].type == "number"
    assert meta["user-posts"].number == user.posts
    assert meta["user-following"].type == "number"
    assert meta["user-following"].number == user.following
    assert meta["user-followers"].type == "number"
    assert meta["user-followers"].number == user.followers
