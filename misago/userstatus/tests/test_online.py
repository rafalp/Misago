from datetime import timedelta

import pytest

from ..models import UserOnline
from ..online import (
    flush_stale_user_online,
    get_or_create_user_online,
    update_user_online,
)


def test_get_or_create_user_online_returns_existing_online_record(
    django_assert_num_queries, user
):
    online = UserOnline.objects.create(user=user)
    user.refresh_from_db()

    with django_assert_num_queries(1):
        result, created = get_or_create_user_online(user)

    assert not created
    assert result.last_seen_at == online.last_seen_at


def test_get_or_create_user_online_returns_existing_online_record_from_user(
    django_assert_num_queries, user
):
    user.online = online = UserOnline.objects.create(user=user)

    with django_assert_num_queries(0):
        result, created = get_or_create_user_online(user)

    assert not created
    assert result.last_seen_at == online.last_seen_at


def test_get_or_create_user_online_creates_new_online_record(
    django_assert_num_queries, user
):
    with django_assert_num_queries(4):
        result, created = get_or_create_user_online(user)

    assert created
    assert result == UserOnline.objects.get(user=user)


def test_update_user_online_updates_online_without_interval(
    django_assert_num_queries, user
):
    online = UserOnline.objects.create(user=user)

    with django_assert_num_queries(1):
        assert update_user_online(online)


def test_update_user_online_updates_online_older_than_interval(
    django_assert_num_queries, user
):
    online = UserOnline.objects.create(user=user)
    online.last_seen_at -= timedelta(seconds=17)
    online.save()

    with django_assert_num_queries(1):
        assert update_user_online(online, interval=15)


def test_update_user_online_doesnt_update_online_less_than_interval(
    django_assert_num_queries, user
):
    online = UserOnline.objects.create(user=user)
    online.last_seen_at -= timedelta(seconds=13)
    online.save()

    with django_assert_num_queries(0):
        assert not update_user_online(online, interval=15)


def test_flush_stale_user_online_doesnt_delete_recent_entries(user):
    online = UserOnline.objects.create(user=user)

    assert flush_stale_user_online(1) == 0

    online.refresh_from_db()


def test_flush_stale_user_online_deletes_old_entries(user):
    online = UserOnline.objects.create(user=user)
    online.last_seen_at -= timedelta(days=12)
    online.save()

    assert flush_stale_user_online(1) == 1

    user.refresh_from_db()
    assert user.last_seen_at == online.last_seen_at

    with pytest.raises(UserOnline.DoesNotExist):
        online.refresh_from_db()
