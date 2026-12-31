import pytest
from django.urls import reverse

from ...test import assert_contains
from ...threadevents.enums import ThreadEventTypeName
from ...threadevents.models import ThreadEvent
from ...threads.models import Thread
from ..members import get_private_thread_members
from ..models import PrivateThreadMember


def test_private_thread_leave_view_displays_confirm_page_on_get_for_thread_owner(
    user_client, user_private_thread
):
    response = user_client.get(
        reverse(
            "misago:private-thread-leave",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Are you sure you want to leave this thread?")


def test_private_thread_leave_view_displays_confirm_page_on_get_for_member(
    other_user_client, user_private_thread
):
    response = other_user_client.get(
        reverse(
            "misago:private-thread-leave",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Are you sure you want to leave this thread?")


def test_private_thread_leave_view_displays_confirm_page_on_get_for_moderator(
    moderator_client, user_private_thread
):
    response = moderator_client.get(
        reverse(
            "misago:private-thread-leave",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Are you sure you want to leave this thread?")


def test_private_thread_leave_view_removes_thread_owner(
    mock_update_thread_members,
    user_client,
    user,
    other_user,
    moderator,
    user_private_thread,
):
    response = user_client.post(
        reverse(
            "misago:private-thread-leave",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert response.status_code == 302
    assert response["location"] == reverse("misago:private-thread-list")

    owner, members = get_private_thread_members(user_private_thread)
    assert owner is None
    assert members == [other_user, moderator]

    ThreadEvent.objects.get(
        actor=user,
        thread=user_private_thread,
        event_type=ThreadEventTypeName.MEMBER_LEFT,
    )

    user_private_thread.refresh_from_db()
    assert user_private_thread.has_events

    mock_update_thread_members.assert_called_with(
        user_private_thread, [user.id for user in members]
    )


def test_private_thread_leave_view_removes_thread_member(
    mock_update_thread_members,
    other_user_client,
    user,
    other_user,
    moderator,
    user_private_thread,
):
    response = other_user_client.post(
        reverse(
            "misago:private-thread-leave",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert response.status_code == 302
    assert response["location"] == reverse("misago:private-thread-list")

    owner, members = get_private_thread_members(user_private_thread)
    assert owner == user
    assert members == [user, moderator]

    ThreadEvent.objects.get(
        actor=other_user,
        thread=user_private_thread,
        event_type=ThreadEventTypeName.MEMBER_LEFT,
    )

    user_private_thread.refresh_from_db()
    assert user_private_thread.has_events

    mock_update_thread_members.assert_called_with(
        user_private_thread, [user.id for user in members]
    )


def test_private_thread_leave_view_removes_thread_moderator(
    mock_update_thread_members,
    moderator_client,
    user,
    other_user,
    moderator,
    user_private_thread,
):
    response = moderator_client.post(
        reverse(
            "misago:private-thread-leave",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert response.status_code == 302
    assert response["location"] == reverse("misago:private-thread-list")

    owner, members = get_private_thread_members(user_private_thread)
    assert owner == user
    assert members == [user, other_user]

    ThreadEvent.objects.get(
        actor=moderator,
        thread=user_private_thread,
        event_type=ThreadEventTypeName.MEMBER_LEFT,
    )

    user_private_thread.refresh_from_db()
    assert user_private_thread.has_events

    mock_update_thread_members.assert_called_with(
        user_private_thread, [user.id for user in members]
    )


def test_private_thread_member_deletes_thread_when_last_member_leaves(
    user_client, user, user_private_thread
):
    PrivateThreadMember.objects.exclude(user=user).delete()
    assert PrivateThreadMember.objects.count() == 1

    response = user_client.post(
        reverse(
            "misago:private-thread-leave",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert response.status_code == 302
    assert response["location"] == reverse("misago:private-thread-list")

    owner, members = get_private_thread_members(user_private_thread)
    assert owner is None
    assert members == []

    with pytest.raises(Thread.DoesNotExist):
        user_private_thread.refresh_from_db()


def test_private_thread_leave_view_shows_error_if_non_member_thread_moderator_leaves(
    moderator_client, moderator, user_private_thread
):
    user_private_thread.is_unapproved = True
    user_private_thread.save()

    PrivateThreadMember.objects.filter(user=moderator).delete()

    response = moderator_client.post(
        reverse(
            "misago:private-thread-leave",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(
        response,
        "You can&#x27;t leave this private thread because you&#x27;re not a member.",
        status_code=403,
    )


def test_private_thread_leave_view_returns_403_if_user_cant_use_private_threads(
    user_client, registered_group
):
    registered_group.can_use_private_threads = False
    registered_group.save()

    response = user_client.post(
        reverse(
            "misago:private-thread-leave",
            kwargs={
                "thread_id": 1,
                "slug": "thread",
            },
        ),
    )
    assert_contains(response, "You can&#x27;t use private threads.", 403)


def test_private_thread_leave_view_returns_404_if_thread_doesnt_exist(
    user_client,
):
    response = user_client.post(
        reverse(
            "misago:private-thread-leave",
            kwargs={
                "thread_id": 1,
                "slug": "thread",
            },
        ),
    )
    assert response.status_code == 404


def test_private_thread_leave_view_returns_404_if_user_cant_access_thread(
    user_client, private_thread
):
    response = user_client.post(
        reverse(
            "misago:private-thread-leave",
            kwargs={
                "thread_id": private_thread.id,
                "slug": private_thread.slug,
            },
        ),
    )
    assert response.status_code == 404


def test_private_thread_leave_view_returns_404_if_thread_is_not_private(
    user_client, thread
):
    response = user_client.post(
        reverse(
            "misago:private-thread-leave",
            kwargs={
                "thread_id": thread.id,
                "slug": thread.slug,
            },
        ),
    )
    assert response.status_code == 404


def test_private_thread_leave_view_returns_403_if_thread_owner_leaves_locked_thread(
    user_client, user, user_private_thread
):
    user_private_thread.is_locked = True
    user_private_thread.save()

    response = user_client.post(
        reverse(
            "misago:private-thread-leave",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "This thread is locked.", status_code=403)
