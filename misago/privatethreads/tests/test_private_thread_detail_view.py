from django.urls import reverse
from django.utils import timezone

from ...notifications.threads import watch_thread
from ...permissions.models import Moderator
from ...test import assert_contains, assert_not_contains
from ..models import PrivateThreadMember


def test_private_thread_detail_view_displays_login_required_page_to_anonymous_user(
    db, client
):
    response = client.get(
        reverse(
            "misago:private-thread", kwargs={"thread_id": 1, "slug": "private-thread"}
        )
    )
    assert_contains(response, "Sign in to view private threads", status_code=401)


def test_private_thread_detail_view_shows_error_403_to_users_without_private_threads_permission(
    user_client, registered_group, other_user_private_thread
):
    registered_group.can_use_private_threads = False
    registered_group.save()

    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "You can&#x27;t use private threads.", 403)


def test_private_thread_detail_view_shows_error_404_if_thread_doesnt_exist(user_client):
    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": 100,
                "slug": "not-found",
            },
        )
    )
    assert response.status_code == 404


def test_private_thread_detail_view_shows_error_404_to_users_who_cant_see_thread(
    user_client, private_thread
):
    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": private_thread.id,
                "slug": private_thread.slug,
            },
        )
    )
    assert response.status_code == 404


def test_private_thread_detail_view_shows_user_their_thread(
    user_client, user_private_thread
):
    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, user_private_thread.title)


def test_private_thread_detail_view_shows_user_other_user_thread(
    user_client, other_user_private_thread
):
    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
            },
        )
    )
    assert_contains(response, other_user_private_thread.title)


def test_private_thread_detail_view_shows_private_threads_moderator_other_user_thread(
    user_client, user, other_user_private_thread
):
    Moderator.objects.create(
        user=user,
        is_global=False,
        private_threads=True,
    )

    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
            },
        )
    )
    assert_contains(response, other_user_private_thread.title)


def test_private_thread_detail_view_shows_global_moderator_other_user_thread(
    moderator_client, other_user_private_thread
):
    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
            },
        )
    )
    assert_contains(response, other_user_private_thread.title)


def test_private_thread_detail_view_shows_user_deleted_user_thread(
    user_client, user, private_thread
):
    PrivateThreadMember.objects.create(user=user, thread=private_thread)

    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": private_thread.id,
                "slug": private_thread.slug,
            },
        )
    )
    assert_contains(response, private_thread.title)


def test_private_thread_detail_view_shows_private_threads_moderator_deleted_user_thread(
    user_client, user, private_thread
):
    PrivateThreadMember.objects.create(user=user, thread=private_thread)

    Moderator.objects.create(
        user=user,
        is_global=False,
        private_threads=True,
    )

    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": private_thread.id,
                "slug": private_thread.slug,
            },
        )
    )
    assert_contains(response, private_thread.title)


def test_private_thread_detail_view_shows_global_moderator_deleted_user_thread(
    moderator_client, moderator, private_thread
):
    PrivateThreadMember.objects.create(user=moderator, thread=private_thread)

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": private_thread.id,
                "slug": private_thread.slug,
            },
        )
    )
    assert_contains(response, private_thread.title)


def test_private_thread_detail_view_shows_user_their_thread_in_htmx(
    user_client, user_private_thread
):
    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        ),
        headers={"hx-request": "true"},
    )
    assert_contains(response, user_private_thread.title)


def test_private_thread_detail_view_shows_user_other_user_thread_in_htmx(
    user_client, other_user_private_thread
):
    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
            },
        ),
        headers={"hx-request": "true"},
    )
    assert_contains(response, other_user_private_thread.title)


def test_private_thread_detail_view_shows_private_threads_moderator_other_user_thread_in_htmx(
    user_client, user, other_user_private_thread
):
    Moderator.objects.create(
        user=user,
        is_global=False,
        private_threads=True,
    )

    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
            },
        ),
        headers={"hx-request": "true"},
    )
    assert_contains(response, other_user_private_thread.title)


def test_private_thread_detail_view_shows_global_moderator_other_user_thread_in_htmx(
    moderator_client, other_user_private_thread
):
    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
            },
        ),
        headers={"hx-request": "true"},
    )
    assert_contains(response, other_user_private_thread.title)


def test_private_thread_detail_view_shows_user_deleted_user_thread_in_htmx(
    user_client, user, private_thread
):
    PrivateThreadMember.objects.create(user=user, thread=private_thread)

    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": private_thread.id,
                "slug": private_thread.slug,
            },
        ),
        headers={"hx-request": "true"},
    )
    assert_contains(response, private_thread.title)


def test_private_thread_detail_view_shows_private_threads_moderator_deleted_user_thread_in_htmx(
    user_client, user, private_thread
):
    PrivateThreadMember.objects.create(user=user, thread=private_thread)

    Moderator.objects.create(
        user=user,
        is_global=False,
        private_threads=True,
    )

    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": private_thread.id,
                "slug": private_thread.slug,
            },
        ),
        headers={"hx-request": "true"},
    )
    assert_contains(response, private_thread.title)


def test_private_thread_detail_view_shows_global_moderator_deleted_user_thread_in_htmx(
    moderator_client, moderator, private_thread
):
    PrivateThreadMember.objects.create(user=moderator, thread=private_thread)

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": private_thread.id,
                "slug": private_thread.slug,
            },
        ),
        headers={"hx-request": "true"},
    )
    assert_contains(response, private_thread.title)


def test_private_thread_detail_view_returns_redirect_to_valid_url_if_slug_is_invalid(
    user_client, other_user_private_thread
):
    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": "invalid-slug",
            },
        )
    )
    assert response.status_code == 301
    assert response["location"] == reverse(
        "misago:private-thread",
        kwargs={
            "thread_id": other_user_private_thread.id,
            "slug": other_user_private_thread.slug,
        },
    )


def test_private_thread_detail_view_ignores_invalid_slug_in_htmx(
    user_client, other_user_private_thread
):
    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": "invalid-slug",
            },
        ),
        headers={"hx-request": "true"},
    )
    assert response.status_code == 200


def test_private_thread_detail_view_shows_watch_thread_option_to_user(
    user_client, user_private_thread
):
    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(
        response,
        reverse(
            "misago:private-thread-watch",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        ),
    )


def test_private_thread_detail_view_shows_watched_thread(
    user_client, user, user_private_thread
):
    watch_thread(user_private_thread, user, send_emails=False)

    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(
        response,
        reverse(
            "misago:private-thread-watch",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        ),
    )


def test_private_thread_detail_view_shows_watched_thread_with_email_notifications(
    user_client, user, user_private_thread
):
    watch_thread(user_private_thread, user, send_emails=True)

    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(
        response,
        reverse(
            "misago:private-thread-watch",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        ),
    )


def test_private_thread_detail_view_shows_thread_members_to_thread_owner(
    user_client, user_private_thread, user, other_user, moderator
):
    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, user_private_thread.title)
    assert_contains(response, "3 members")
    assert_contains(response, user.username)
    assert_contains(response, other_user.username)
    assert_contains(response, moderator.username)


def test_private_thread_detail_view_shows_thread_members_to_other_user(
    user_client, other_user_private_thread, user, other_user, moderator
):
    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
            },
        )
    )
    assert_contains(response, other_user_private_thread.title)
    assert_contains(response, "3 members")
    assert_contains(response, user.username)
    assert_contains(response, other_user.username)
    assert_contains(response, moderator.username)


def test_private_thread_detail_view_shows_thread_members_to_moderator(
    moderator_client, user_private_thread, user, other_user, moderator
):
    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, user_private_thread.title)
    assert_contains(response, "3 members")
    assert_contains(response, user.username)
    assert_contains(response, other_user.username)
    assert_contains(response, moderator.username)


def test_private_thread_detail_view_shows_leave_thread_option_to_thread_owner(
    user_client, user_private_thread
):
    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, user_private_thread.title)
    assert_contains(
        response,
        reverse(
            "misago:private-thread-leave",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        ),
    )


def test_private_thread_detail_view_shows_leave_thread_option_to_thread_member(
    user_client, other_user_private_thread
):
    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
            },
        )
    )
    assert_contains(response, other_user_private_thread.title)
    assert_contains(
        response,
        reverse(
            "misago:private-thread-leave",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
            },
        ),
    )


def test_private_thread_detail_view_doesnt_shows_leave_thread_option_to_non_member_moderator(
    moderator_client, moderator, user_private_thread
):
    user_private_thread.is_unapproved = True
    user_private_thread.save()

    PrivateThreadMember.objects.filter(user=moderator).delete()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, user_private_thread.title)
    assert_not_contains(
        response,
        reverse(
            "misago:private-thread-leave",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        ),
    )


def test_private_thread_detail_view_shows_locked_deleted_user_thread_to_user(
    user_client, user_private_thread
):
    user_private_thread.starter_id = None
    user_private_thread.is_locked = True
    user_private_thread.save()

    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Locked for new replies.")


def test_private_thread_detail_view_shows_locked_user_thread_to_user(
    user_client, user_private_thread
):
    user_private_thread.is_locked = True
    user_private_thread.save()

    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Locked for new replies.")


def test_private_thread_detail_view_shows_locked_user_thread_to_moderator(
    moderator_client, user_private_thread
):
    user_private_thread.is_locked = True
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Locked for new replies.")


def test_private_thread_detail_view_shows_locked_thread_with_locked_at_timestamp_to_moderator(
    moderator_client, user_private_thread
):
    user_private_thread.is_locked = True
    user_private_thread.locked_at = timezone.now()
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Locked for new replies.")


def test_private_thread_detail_view_shows_locked_thread_with_locked_at_timestamp_with_reason_to_moderator(
    moderator_client, user_private_thread
):
    user_private_thread.is_locked = True
    user_private_thread.locked_at = timezone.now()
    user_private_thread.lock_reason = "Lorem ipsum"
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Locked for new replies.")
    assert_contains(response, "Reason: Lorem ipsum")


def test_private_thread_detail_view_shows_locked_by_deleted_user_thread_with_locked_at_timestamp_to_moderator(
    moderator_client, user_private_thread
):
    user_private_thread.is_locked = True
    user_private_thread.locked_at = timezone.now()
    user_private_thread.locked_by_name = "DeletedUser"
    user_private_thread.locked_by_slug = "deleteduser"
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Locked for new replies.")


def test_private_thread_detail_view_shows_locked_by_user_thread_with_locked_at_timestamp_to_moderator(
    moderator_client, user_private_thread, other_user
):
    user_private_thread.is_locked = True
    user_private_thread.locked_at = timezone.now()
    user_private_thread.locked_by = other_user
    user_private_thread.locked_by_name = other_user.username
    user_private_thread.locked_by_slug = other_user.slug
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Locked for new replies.")


def test_private_thread_detail_view_shows_locked_by_deleted_user_thread_with_locked_at_timestamp_and_reason_to_moderator(
    moderator_client, user_private_thread
):
    user_private_thread.is_locked = True
    user_private_thread.locked_at = timezone.now()
    user_private_thread.locked_by_name = "DeletedUser"
    user_private_thread.locked_by_slug = "deleteduser"
    user_private_thread.lock_reason = "Lorem ipsum"
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Locked for new replies.")
    assert_contains(response, "DeletedUser")
    assert_contains(response, "Reason: Lorem ipsum")


def test_private_thread_detail_view_shows_locked_by_user_thread_with_locked_at_timestamp_and_reason_to_moderator(
    moderator_client, user_private_thread, other_user
):
    user_private_thread.is_locked = True
    user_private_thread.locked_at = timezone.now()
    user_private_thread.locked_by = other_user
    user_private_thread.locked_by_name = other_user.username
    user_private_thread.locked_by_slug = other_user.slug
    user_private_thread.lock_reason = "Lorem ipsum"
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Locked for new replies.")
    assert_contains(response, other_user.username)
    assert_contains(response, "Reason: Lorem ipsum")


def test_private_thread_detail_view_shows_locked_by_deleted_user_thread_to_moderator(
    moderator_client, user_private_thread
):
    user_private_thread.is_locked = True
    user_private_thread.locked_by_name = "DeletedUser"
    user_private_thread.locked_by_slug = "deleteduser"
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Locked for new replies.")
    assert_contains(response, "DeletedUser")


def test_private_thread_detail_view_shows_locked_by_user_thread_to_moderator(
    moderator_client, user_private_thread, other_user
):
    user_private_thread.is_locked = True
    user_private_thread.locked_by = other_user
    user_private_thread.locked_by_name = other_user.username
    user_private_thread.locked_by_slug = other_user.slug
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Locked for new replies.")
    assert_contains(response, other_user.username)


def test_private_thread_detail_view_shows_locked_by_deleted_user_thread_with_reason_to_moderator(
    moderator_client, user_private_thread
):
    user_private_thread.is_locked = True
    user_private_thread.locked_by_name = "DeletedUser"
    user_private_thread.locked_by_slug = "deleteduser"
    user_private_thread.lock_reason = "Lorem ipsum"
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Locked for new replies.")
    assert_contains(response, "DeletedUser")
    assert_contains(response, "Reason: Lorem ipsum")


def test_private_thread_detail_view_shows_locked_by_user_thread_with_reason_to_moderator(
    moderator_client, user_private_thread, other_user
):
    user_private_thread.is_locked = True
    user_private_thread.locked_by = other_user
    user_private_thread.locked_by_name = other_user.username
    user_private_thread.locked_by_slug = other_user.slug
    user_private_thread.lock_reason = "Lorem ipsum"
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Locked for new replies.")
    assert_contains(response, other_user.username)
    assert_contains(response, "Reason: Lorem ipsum")


def test_private_thread_detail_view_shows_locked_thread_with_reason_to_moderator(
    moderator_client, user_private_thread
):
    user_private_thread.is_locked = True
    user_private_thread.lock_reason = "Lorem ipsum"
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Locked for new replies.")
    assert_contains(response, "Reason: Lorem ipsum")


def test_private_thread_detail_view_shows_hidden_deleted_user_thread_to_moderator(
    moderator_client, user_private_thread
):
    user_private_thread.starter_id = None
    user_private_thread.last_poster_id = None
    user_private_thread.is_hidden = True
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Hidden and visible only to moderators.")


def test_private_thread_detail_view_shows_hidden_user_thread_to_moderator(
    moderator_client, user_private_thread
):
    user_private_thread.is_hidden = True
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Hidden and visible only to moderators.")


def test_private_thread_detail_view_shows_hidden_thread_with_hidden_at_timestamp_to_moderator(
    moderator_client, user_private_thread
):
    user_private_thread.is_hidden = True
    user_private_thread.hidden_at = timezone.now()
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Hidden and visible only to moderators.")


def test_private_thread_detail_view_shows_hidden_thread_with_hidden_at_timestamp_with_reason_to_moderator(
    moderator_client, user_private_thread
):
    user_private_thread.is_hidden = True
    user_private_thread.hidden_at = timezone.now()
    user_private_thread.hide_reason = "Lorem ipsum"
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Hidden and visible only to moderators.")
    assert_contains(response, "Reason: Lorem ipsum")


def test_private_thread_detail_view_shows_hidden_by_deleted_user_thread_with_hidden_at_timestamp_to_moderator(
    moderator_client, user_private_thread
):
    user_private_thread.is_hidden = True
    user_private_thread.hidden_at = timezone.now()
    user_private_thread.hidden_by_name = "DeletedUser"
    user_private_thread.hidden_by_slug = "deleteduser"
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Hidden and visible only to moderators.")


def test_private_thread_detail_view_shows_hidden_by_user_thread_with_hidden_at_timestamp_to_moderator(
    moderator_client, user_private_thread, other_user
):
    user_private_thread.is_hidden = True
    user_private_thread.hidden_at = timezone.now()
    user_private_thread.hidden_by = other_user
    user_private_thread.hidden_by_name = other_user.username
    user_private_thread.hidden_by_slug = other_user.slug
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Hidden and visible only to moderators.")


def test_private_thread_detail_view_shows_hidden_by_deleted_user_thread_with_hidden_at_timestamp_and_reason_to_moderator(
    moderator_client, user_private_thread
):
    user_private_thread.is_hidden = True
    user_private_thread.hidden_at = timezone.now()
    user_private_thread.hidden_by_name = "DeletedUser"
    user_private_thread.hidden_by_slug = "deleteduser"
    user_private_thread.hide_reason = "Lorem ipsum"
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Hidden and visible only to moderators.")
    assert_contains(response, "DeletedUser")
    assert_contains(response, "Reason: Lorem ipsum")


def test_private_thread_detail_view_shows_hidden_by_user_thread_with_hidden_at_timestamp_and_reason_to_moderator(
    moderator_client, user_private_thread, other_user
):
    user_private_thread.is_hidden = True
    user_private_thread.hidden_at = timezone.now()
    user_private_thread.hidden_by = other_user
    user_private_thread.hidden_by_name = other_user.username
    user_private_thread.hidden_by_slug = other_user.slug
    user_private_thread.hide_reason = "Lorem ipsum"
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Hidden and visible only to moderators.")
    assert_contains(response, other_user.username)
    assert_contains(response, "Reason: Lorem ipsum")


def test_private_thread_detail_view_shows_hidden_by_deleted_user_thread_to_moderator(
    moderator_client, user_private_thread
):
    user_private_thread.is_hidden = True
    user_private_thread.hidden_by_name = "DeletedUser"
    user_private_thread.hidden_by_slug = "deleteduser"
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Hidden and visible only to moderators.")
    assert_contains(response, "DeletedUser")


def test_private_thread_detail_view_shows_hidden_by_user_thread_to_moderator(
    moderator_client, user_private_thread, other_user
):
    user_private_thread.is_hidden = True
    user_private_thread.hidden_by = other_user
    user_private_thread.hidden_by_name = other_user.username
    user_private_thread.hidden_by_slug = other_user.slug
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Hidden and visible only to moderators.")
    assert_contains(response, other_user.username)


def test_private_thread_detail_view_shows_hidden_by_deleted_user_thread_with_reason_to_moderator(
    moderator_client, user_private_thread
):
    user_private_thread.is_hidden = True
    user_private_thread.hidden_by_name = "DeletedUser"
    user_private_thread.hidden_by_slug = "deleteduser"
    user_private_thread.hide_reason = "Lorem ipsum"
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Hidden and visible only to moderators.")
    assert_contains(response, "DeletedUser")
    assert_contains(response, "Reason: Lorem ipsum")


def test_private_thread_detail_view_shows_hidden_by_user_thread_with_reason_to_moderator(
    moderator_client, user_private_thread, other_user
):
    user_private_thread.is_hidden = True
    user_private_thread.hidden_by = other_user
    user_private_thread.hidden_by_name = other_user.username
    user_private_thread.hidden_by_slug = other_user.slug
    user_private_thread.hide_reason = "Lorem ipsum"
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Hidden and visible only to moderators.")
    assert_contains(response, other_user.username)
    assert_contains(response, "Reason: Lorem ipsum")


def test_private_thread_detail_view_shows_hidden_thread_with_reason_to_moderator(
    moderator_client, user_private_thread
):
    user_private_thread.is_hidden = True
    user_private_thread.hide_reason = "Lorem ipsum"
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Hidden and visible only to moderators.")
    assert_contains(response, "Reason: Lorem ipsum")


def test_private_thread_detail_view_shows_unapproved_deleted_user_thread_to_moderator(
    moderator_client, user_private_thread
):
    user_private_thread.starter_id = None
    user_private_thread.last_poster_id = None
    user_private_thread.is_unapproved = True
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(
        response, "Requires moderator approval before other users can see it."
    )


def test_private_thread_detail_view_shows_unapproved_user_thread_to_starter(
    user_client, user_private_thread
):
    user_private_thread.is_unapproved = True
    user_private_thread.save()

    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(
        response, "Requires moderator approval before other users can see it."
    )


def test_private_thread_detail_view_shows_unapproved_user_thread_to_moderator(
    moderator_client, user_private_thread
):
    user_private_thread.is_unapproved = True
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(
        response, "Requires moderator approval before other users can see it."
    )


def test_private_thread_detail_view_shows_requires_reply_approval_status_message_to_moderator(
    moderator_client, user_private_thread
):
    user_private_thread.require_reply_approval = True
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(
        response,
        "New replies require moderator approval before they will be visible to other users.",
    )


def test_private_thread_detail_view_shows_requires_reply_approval_status_message_to_user(
    user_client, user_private_thread
):
    user_private_thread.require_reply_approval = True
    user_private_thread.save()

    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(
        response,
        "New replies require moderator approval before they will be visible to other users.",
    )


def test_private_thread_detail_view_shows_unapproved_posts_status_message_to_moderator(
    moderator_client, user_private_thread
):
    user_private_thread.has_unapproved_posts = True
    user_private_thread.save()

    response = moderator_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_contains(response, "Unapproved posts.")
    assert_contains(
        response,
        reverse(
            "misago:private-thread-post-unapproved",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        ),
    )


def test_private_thread_detail_view_doesnt_show_unapproved_posts_status_message_to_user(
    user_client, user_private_thread
):
    user_private_thread.has_unapproved_posts = True
    user_private_thread.save()

    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        )
    )
    assert_not_contains(response, "Unapproved posts.")
    assert_not_contains(
        response,
        reverse(
            "misago:private-thread-post-unapproved",
            kwargs={
                "thread_id": user_private_thread.id,
                "slug": user_private_thread.slug,
            },
        ),
    )


def test_private_thread_detail_view_shows_error_404_if_thread_is_accessed(
    user_client, thread
):
    response = user_client.get(
        reverse(
            "misago:private-thread",
            kwargs={"thread_id": thread.id, "slug": thread.slug},
        ),
    )
    assert_not_contains(response, thread.title, status_code=404)
