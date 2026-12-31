import pytest
from django.urls import reverse

from ..breadcrumbs import get_user_breadcrumbs
from ..groupsproxy import GroupsProxy


def test_get_user_breadcrumbs_returns_breadcrumbs(rf, cache_versions, user):
    request = rf.get("/")
    request.groups = GroupsProxy(cache_versions)

    breadcrumbs = get_user_breadcrumbs(request, user)

    assert breadcrumbs == {
        "id": "breadcrumbs",
        "template_name": "misago/breadcrumbs/user.html",
        "items": [
            {
                "type": "index",
                "label": "Home",
                "url": reverse("misago:index"),
            },
            {
                "type": "users",
                "label": "Users",
                "url": reverse("misago:users"),
            },
        ],
    }


def test_get_user_breadcrumbs_returns_breadcrumbs_with_group(
    rf, cache_versions, members_group, user
):
    members_group.is_page = True
    members_group.save()

    request = rf.get("/")
    request.groups = GroupsProxy(cache_versions)

    breadcrumbs = get_user_breadcrumbs(request, user)

    assert breadcrumbs == {
        "id": "breadcrumbs",
        "template_name": "misago/breadcrumbs/user.html",
        "items": [
            {
                "type": "index",
                "label": "Home",
                "url": reverse("misago:index"),
            },
            {
                "type": "users",
                "label": "Users",
                "url": reverse("misago:users"),
            },
            {
                "type": "group",
                "label": members_group.name,
                "url": "/todo",
            },
        ],
    }


def test_get_user_breadcrumbs_returns_breadcrumbs_including_user(
    rf, cache_versions, user
):
    request = rf.get("/")
    request.groups = GroupsProxy(cache_versions)

    breadcrumbs = get_user_breadcrumbs(request, user, include_user=True)

    assert breadcrumbs == {
        "id": "breadcrumbs",
        "template_name": "misago/breadcrumbs/user.html",
        "items": [
            {
                "type": "index",
                "label": "Home",
                "url": reverse("misago:index"),
            },
            {
                "type": "users",
                "label": "Users",
                "url": reverse("misago:users"),
            },
            {
                "type": "user",
                "label": user.username,
                "url": reverse(
                    "misago:user", kwargs={"user_id": user.id, "slug": user.slug}
                ),
            },
        ],
    }
