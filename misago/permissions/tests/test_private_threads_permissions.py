import pytest
from django.core.exceptions import PermissionDenied
from django.http import Http404

from ...privatethreads.models import PrivateThreadMember
from ..enums import CanEditOwnContent, CanHideOwnContent, PermissionValue
from ..models import Moderator
from ..privatethreads import (
    check_add_private_thread_members_permission,
    check_change_private_thread_owner_permission,
    check_edit_private_thread_permission,
    check_edit_private_thread_post_permission,
    check_hide_private_thread_permission,
    check_hide_private_thread_post_permission,
    check_locked_private_thread_permission,
    check_private_threads_permission,
    check_remove_private_thread_member_permission,
    check_reply_private_thread_permission,
    check_see_private_thread_permission,
    check_see_private_thread_post_permission,
    check_start_private_threads_permission,
    filter_private_thread_posts_queryset,
    filter_private_threads_posts_queryset,
    filter_private_threads_queryset,
)
from ..proxy import UserPermissionsProxy


def test_check_edit_private_thread_permission_passes_if_user_is_starter(
    user, user_private_thread, cache_versions
):
    permissions = UserPermissionsProxy(user, cache_versions)
    check_edit_private_thread_permission(permissions, user_private_thread)


def test_check_edit_private_thread_permission_passes_if_user_is_starter_in_thread_without_replies(
    user, user_private_thread, cache_versions
):
    user.group.can_edit_own_threads = CanEditOwnContent.YES_IF_NO_REPLIES
    user.group.save()

    permissions = UserPermissionsProxy(user, cache_versions)
    check_edit_private_thread_permission(permissions, user_private_thread)


def test_check_edit_private_thread_permission_passes_if_user_is_starter_in_time_limit(
    user, user_private_thread, cache_versions
):
    user.group.own_posts_edit_time_limit = 5
    user.group.save()

    permissions = UserPermissionsProxy(user, cache_versions)
    check_edit_private_thread_permission(permissions, user_private_thread)


def test_check_edit_private_thread_permission_fails_if_user_has_no_edit_permission(
    user, user_private_thread, cache_versions
):
    user.group.can_edit_own_threads = CanEditOwnContent.NEVER
    user.group.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_edit_private_thread_permission(permissions, user_private_thread)


def test_check_edit_private_thread_permission_fails_if_user_is_not_thread_owner(
    user, other_user_private_thread, cache_versions
):
    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_edit_private_thread_permission(permissions, other_user_private_thread)


def test_check_edit_private_thread_permission_fails_if_user_is_starter_in_thread_with_replies(
    thread_reply_factory, user, user_private_thread, cache_versions
):
    user.group.can_edit_own_threads = CanEditOwnContent.YES_IF_NO_REPLIES
    user.group.save()

    thread_reply_factory(user_private_thread)

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_edit_private_thread_permission(permissions, user_private_thread)


def test_check_edit_private_thread_permission_fails_if_user_is_out_of_time_limit(
    user, user_private_thread, cache_versions
):
    user.group.own_threads_edit_time_limit = 1
    user.group.save()

    user_private_thread.started_at = user_private_thread.started_at.replace(year=2015)
    user_private_thread.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_edit_private_thread_permission(permissions, user_private_thread)


def test_check_edit_private_thread_permission_passes_for_global_moderator_if_out_of_time(
    moderator, user_private_thread, cache_versions
):
    moderator.group.own_threads_edit_time_limit = 1
    moderator.group.save()

    user_private_thread.started_at = user_private_thread.started_at.replace(year=2015)
    user_private_thread.save()

    permissions = UserPermissionsProxy(moderator, cache_versions)
    check_edit_private_thread_permission(permissions, user_private_thread)


def test_check_edit_private_thread_permission_passes_for_private_threads_moderator_if_out_of_time(
    user, user_private_thread, cache_versions
):
    Moderator.objects.create(
        user=user,
        is_global=False,
        private_threads=True,
    )

    user.group.own_threads_edit_time_limit = 1
    user.group.save()

    user_private_thread.started_at = user_private_thread.started_at.replace(year=2015)
    user_private_thread.save()

    permissions = UserPermissionsProxy(user, cache_versions)
    check_edit_private_thread_permission(permissions, user_private_thread)


def test_check_edit_private_thread_permission_fails_if_thread_is_locked(
    user, user_private_thread, cache_versions
):
    user_private_thread.is_locked = True
    user_private_thread.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_edit_private_thread_permission(permissions, user_private_thread)


def test_check_edit_private_thread_permission_passes_for_global_moderator_if_thread_is_locked(
    moderator, user_private_thread, cache_versions
):
    user_private_thread.is_locked = True
    user_private_thread.save()

    permissions = UserPermissionsProxy(moderator, cache_versions)
    check_edit_private_thread_permission(permissions, user_private_thread)


def test_check_edit_private_thread_permission_passes_for_private_threads_moderator_if_thread_is_locked(
    user, user_private_thread, cache_versions
):
    Moderator.objects.create(
        user=user,
        is_global=False,
        private_threads=True,
    )

    user_private_thread.is_locked = True
    user_private_thread.save()

    permissions = UserPermissionsProxy(user, cache_versions)
    check_edit_private_thread_permission(permissions, user_private_thread)


def test_check_edit_private_thread_post_permission_passes_if_user_is_poster(
    user, private_thread, private_thread_user_reply, cache_versions
):
    PrivateThreadMember.objects.create(thread=private_thread, user=user)

    permissions = UserPermissionsProxy(user, cache_versions)
    check_edit_private_thread_post_permission(
        permissions, private_thread, private_thread_user_reply
    )


def test_check_edit_thread_post_permission_passes_if_user_is_poster_without_replies(
    user, private_thread, private_thread_user_reply, cache_versions
):
    user.group.can_edit_own_posts = CanEditOwnContent.YES_IF_NO_REPLIES
    user.group.save()

    PrivateThreadMember.objects.create(thread=private_thread, user=user)

    permissions = UserPermissionsProxy(user, cache_versions)
    check_edit_private_thread_post_permission(
        permissions, private_thread, private_thread_user_reply
    )


def test_check_edit_private_thread_post_permission_passes_if_user_is_poster_in_time_limit(
    user, private_thread, private_thread_user_reply, cache_versions
):
    PrivateThreadMember.objects.create(thread=private_thread, user=user)

    user.group.own_posts_edit_time_limit = 5
    user.group.save()

    permissions = UserPermissionsProxy(user, cache_versions)
    check_edit_private_thread_post_permission(
        permissions, private_thread, private_thread_user_reply
    )


def test_check_edit_private_thread_post_permission_fails_if_user_has_no_edit_permission(
    user, private_thread, private_thread_user_reply, cache_versions
):
    PrivateThreadMember.objects.create(thread=private_thread, user=user)

    user.group.can_edit_own_posts = CanEditOwnContent.NEVER
    user.group.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_edit_private_thread_post_permission(
            permissions, private_thread, private_thread_user_reply
        )


def test_check_edit_private_thread_post_permission_fails_if_user_is_not_poster(
    user, private_thread, private_thread_reply, cache_versions
):
    PrivateThreadMember.objects.create(thread=private_thread, user=user)

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_edit_private_thread_post_permission(
            permissions, private_thread, private_thread_reply
        )


def test_check_edit_thread_post_permission_fails_if_user_is_poster_with_replies(
    thread_reply_factory,
    user,
    private_thread,
    private_thread_user_reply,
    cache_versions,
):
    user.group.can_edit_own_posts = CanEditOwnContent.YES_IF_NO_REPLIES
    user.group.save()

    thread_reply_factory(private_thread)

    PrivateThreadMember.objects.create(thread=private_thread, user=user)

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_edit_private_thread_post_permission(
            permissions, private_thread, private_thread_user_reply
        )


def test_check_edit_private_thread_post_permission_fails_if_user_is_poster_out_of_time_limit(
    user, private_thread, private_thread_user_reply, cache_versions
):
    PrivateThreadMember.objects.create(thread=private_thread, user=user)

    user.group.own_posts_edit_time_limit = 1
    user.group.save()

    private_thread_user_reply.posted_at = private_thread_user_reply.posted_at.replace(
        year=2015
    )
    private_thread_user_reply.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_edit_private_thread_post_permission(
            permissions, private_thread, private_thread_user_reply
        )


def test_check_edit_private_thread_post_permission_fails_if_thread_is_locked(
    user, private_thread, private_thread_user_reply, cache_versions
):
    PrivateThreadMember.objects.create(thread=private_thread, user=user)

    private_thread.is_locked = True
    private_thread.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_edit_private_thread_post_permission(
            permissions, private_thread, private_thread_user_reply
        )


def test_check_edit_private_thread_post_permission_fails_if_post_is_locked(
    user, private_thread, private_thread_user_reply, cache_versions
):
    PrivateThreadMember.objects.create(thread=private_thread, user=user)

    private_thread_user_reply.is_locked = True
    private_thread_user_reply.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_edit_private_thread_post_permission(
            permissions, private_thread, private_thread_user_reply
        )


def test_check_edit_private_thread_post_permission_fails_if_post_is_hidden(
    user, private_thread, private_thread_user_reply, cache_versions
):
    PrivateThreadMember.objects.create(thread=private_thread, user=user)

    private_thread_user_reply.is_hidden = True
    private_thread_user_reply.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_edit_private_thread_post_permission(
            permissions, private_thread, private_thread_user_reply
        )


def test_check_edit_private_thread_post_permission_passes_for_global_moderator_if_thread_is_locked(
    moderator, private_thread, private_thread_user_reply, cache_versions
):
    PrivateThreadMember.objects.create(thread=private_thread, user=moderator)

    private_thread.is_locked = True
    private_thread.save()

    permissions = UserPermissionsProxy(moderator, cache_versions)
    check_edit_private_thread_post_permission(
        permissions, private_thread, private_thread_user_reply
    )


def test_check_edit_private_thread_post_permission_passes_for_private_threads_moderator_if_thread_is_locked(
    user, private_thread, private_thread_user_reply, cache_versions
):
    PrivateThreadMember.objects.create(thread=private_thread, user=user)

    Moderator.objects.create(
        user=user,
        is_global=False,
        private_threads=True,
    )

    private_thread.is_locked = True
    private_thread.save()

    permissions = UserPermissionsProxy(user, cache_versions)
    check_edit_private_thread_post_permission(
        permissions, private_thread, private_thread_user_reply
    )


def test_check_edit_private_thread_post_permission_passes_for_global_moderator_if_post_is_locked(
    moderator, private_thread, private_thread_user_reply, cache_versions
):
    PrivateThreadMember.objects.create(thread=private_thread, user=moderator)

    private_thread_user_reply.is_locked = True
    private_thread_user_reply.save()

    permissions = UserPermissionsProxy(moderator, cache_versions)
    check_edit_private_thread_post_permission(
        permissions, private_thread, private_thread_user_reply
    )


def test_check_edit_private_thread_post_permission_passes_for_private_threads_moderator_if_post_is_locked(
    user, private_thread, private_thread_user_reply, cache_versions
):
    PrivateThreadMember.objects.create(thread=private_thread, user=user)

    Moderator.objects.create(
        user=user,
        is_global=False,
        private_threads=True,
    )

    private_thread_user_reply.is_locked = True
    private_thread_user_reply.save()

    permissions = UserPermissionsProxy(user, cache_versions)
    check_edit_private_thread_post_permission(
        permissions, private_thread, private_thread_user_reply
    )


def test_check_edit_private_thread_post_permission_passes_for_global_moderator_if_post_is_hidden(
    moderator, private_thread, private_thread_user_reply, cache_versions
):
    PrivateThreadMember.objects.create(thread=private_thread, user=moderator)

    private_thread_user_reply.is_hidden = True
    private_thread_user_reply.save()

    permissions = UserPermissionsProxy(moderator, cache_versions)
    check_edit_private_thread_post_permission(
        permissions, private_thread, private_thread_user_reply
    )


def test_check_edit_private_thread_post_permission_passes_for_private_threads_moderator_if_post_is_hidden(
    user, private_thread, private_thread_user_reply, cache_versions
):
    PrivateThreadMember.objects.create(thread=private_thread, user=user)

    Moderator.objects.create(
        user=user,
        is_global=False,
        private_threads=True,
    )

    private_thread_user_reply.is_hidden = True
    private_thread_user_reply.save()

    permissions = UserPermissionsProxy(user, cache_versions)
    check_edit_private_thread_post_permission(
        permissions, private_thread, private_thread_user_reply
    )


def test_check_hide_private_thread_permission_passes_if_user_is_starter(
    user, user_private_thread, cache_versions
):
    user.group.can_hide_own_threads = CanHideOwnContent.YES
    user.group.save()

    permissions = UserPermissionsProxy(user, cache_versions)
    check_hide_private_thread_permission(permissions, user_private_thread)


def test_check_hide_private_thread_permission_passes_if_user_is_starter_in_thread_with_replies(
    user, user_private_thread, user_private_thread_reply, cache_versions
):
    user.group.can_hide_own_threads = CanHideOwnContent.YES
    user.group.save()

    permissions = UserPermissionsProxy(user, cache_versions)
    check_hide_private_thread_permission(permissions, user_private_thread)


def test_check_hide_private_thread_permission_passes_if_user_is_starter_in_thread_without_replies(
    user, user_private_thread, cache_versions
):
    user.group.can_hide_own_threads = CanHideOwnContent.YES_IF_NO_REPLIES
    user.group.save()

    permissions = UserPermissionsProxy(user, cache_versions)
    check_hide_private_thread_permission(permissions, user_private_thread)


def test_check_hide_private_thread_permission_passes_if_user_is_starter_in_time_limit(
    user, user_private_thread, cache_versions
):
    user.group.can_hide_own_threads = CanHideOwnContent.YES
    user.group.own_threads_hide_time_limit = 5
    user.group.save()

    permissions = UserPermissionsProxy(user, cache_versions)
    check_hide_private_thread_permission(permissions, user_private_thread)


def test_check_hide_private_thread_permission_fails_if_user_has_no_hide_permission(
    user, user_private_thread, cache_versions
):
    user.group.can_hide_own_threads = CanHideOwnContent.NEVER
    user.group.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_hide_private_thread_permission(permissions, user_private_thread)


def test_check_hide_private_thread_permission_fails_if_user_is_not_starter(
    user, private_thread, cache_versions
):
    user.group.can_hide_own_threads = CanHideOwnContent.YES
    user.group.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_hide_private_thread_permission(permissions, private_thread)


def test_check_hide_private_thread_permission_fails_if_user_is_starter_in_thread_with_replies(
    user, user_private_thread, user_private_thread_reply, cache_versions
):
    user.group.can_hide_own_threads = CanHideOwnContent.YES_IF_NO_REPLIES
    user.group.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_hide_private_thread_permission(permissions, user_private_thread)


def test_check_hide_private_thread_permission_fails_if_user_is_starter_out_of_time_limit(
    user, user_private_thread, cache_versions
):
    user.group.own_threads_hide_time_limit = 1
    user.group.save()

    user_private_thread.started_at = user_private_thread.started_at.replace(year=2015)
    user_private_thread.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_hide_private_thread_permission(permissions, user_private_thread)


def test_check_hide_private_thread_permission_fails_if_thread_is_locked(
    user, user_private_thread, cache_versions
):
    user.group.can_hide_own_threads = CanHideOwnContent.YES
    user.group.save()

    user_private_thread.is_locked = True
    user_private_thread.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_hide_private_thread_permission(permissions, user_private_thread)


def test_check_hide_private_thread_permission_passes_for_global_moderator_if_thread_is_locked(
    moderator, user_private_thread, cache_versions
):
    user_private_thread.is_locked = True
    user_private_thread.save()

    permissions = UserPermissionsProxy(moderator, cache_versions)
    check_hide_private_thread_permission(permissions, user_private_thread)


def test_check_hide_private_thread_permission_passes_for_private_threads_moderator_if_thread_is_locked(
    user, user_private_thread, cache_versions
):
    Moderator.objects.create(
        user=user,
        is_global=False,
        private_threads=True,
    )

    user_private_thread.is_locked = True
    user_private_thread.save()

    permissions = UserPermissionsProxy(user, cache_versions)
    check_hide_private_thread_permission(permissions, user_private_thread)


def test_check_hide_private_thread_permission_passes_for_global_moderator_if_out_of_time(
    moderator, user_private_thread, cache_versions
):
    moderator.group.own_threads_hide_time_limit = 1
    moderator.group.save()

    user_private_thread.started_at = user_private_thread.started_at.replace(year=2015)
    user_private_thread.save()

    permissions = UserPermissionsProxy(moderator, cache_versions)
    check_hide_private_thread_permission(permissions, user_private_thread)


def test_check_hide_private_thread_permission_passes_for_private_threads_moderator_if_out_of_time(
    user, user_private_thread, cache_versions
):
    Moderator.objects.create(
        user=user,
        is_global=False,
        private_threads=True,
    )

    user.group.own_threads_hide_time_limit = 1
    user.group.save()

    user_private_thread.started_at = user_private_thread.started_at.replace(year=2015)
    user_private_thread.save()

    permissions = UserPermissionsProxy(user, cache_versions)
    check_hide_private_thread_permission(permissions, user_private_thread)


def test_check_hide_private_thread_post_permission_passes_if_user_is_poster(
    thread_reply_factory, user, other_user_private_thread, cache_versions
):
    user_reply = thread_reply_factory(other_user_private_thread, poster=user)

    user.group.can_hide_own_replies = CanHideOwnContent.YES
    user.group.save()

    permissions = UserPermissionsProxy(user, cache_versions)
    check_hide_private_thread_post_permission(permissions, user_reply)


def test_check_hide_private_thread_post_permission_passes_if_user_is_poster_and_post_has_no_replies(
    thread_reply_factory, user, other_user_private_thread, cache_versions
):
    user_reply = thread_reply_factory(other_user_private_thread, poster=user)

    user.group.can_hide_own_replies = CanHideOwnContent.YES_IF_NO_REPLIES
    user.group.save()

    permissions = UserPermissionsProxy(user, cache_versions)
    check_hide_private_thread_post_permission(permissions, user_reply)


def test_check_hide_private_thread_post_permission_passes_if_user_is_poster_in_time_limit(
    thread_reply_factory, user, other_user_private_thread, cache_versions
):
    user_reply = thread_reply_factory(other_user_private_thread, poster=user)

    user.group.can_hide_own_replies = CanHideOwnContent.YES
    user.group.own_replies_hide_time_limit = 5
    user.group.save()

    permissions = UserPermissionsProxy(user, cache_versions)
    check_hide_private_thread_post_permission(permissions, user_reply)


def test_check_hide_private_thread_post_permission_fails_if_user_has_no_hide_permission(
    thread_reply_factory, user, other_user_private_thread, cache_versions
):
    user_reply = thread_reply_factory(other_user_private_thread, poster=user)

    user.group.can_hide_own_replies = CanHideOwnContent.NEVER
    user.group.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_hide_private_thread_post_permission(permissions, user_reply)


def test_check_hide_private_thread_post_permission_fails_if_user_is_not_poster(
    user, user_private_thread_reply, cache_versions
):
    user.group.can_hide_own_replies = CanHideOwnContent.YES
    user.group.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_hide_private_thread_post_permission(
            permissions, user_private_thread_reply
        )


def test_check_hide_private_thread_post_permission_fails_if_user_is_poster_but_post_has_replies(
    thread_reply_factory, user, other_user_private_thread, cache_versions
):
    user_reply = thread_reply_factory(other_user_private_thread, poster=user)
    thread_reply_factory(other_user_private_thread)

    user.group.can_hide_own_replies = CanHideOwnContent.YES_IF_NO_REPLIES
    user.group.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_hide_private_thread_post_permission(permissions, user_reply)


def test_check_hide_private_thread_post_permission_fails_if_user_is_poster_out_of_time_limit(
    thread_reply_factory, user, other_user_private_thread, cache_versions
):
    user_reply = thread_reply_factory(
        other_user_private_thread, poster=user, posted_at=-500
    )

    user.group.can_hide_own_replies = CanHideOwnContent.YES
    user.group.own_replies_hide_time_limit = 1
    user.group.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_hide_private_thread_post_permission(permissions, user_reply)


def test_check_hide_private_thread_post_permission_fails_if_thread_is_locked(
    thread_reply_factory, user, other_user_private_thread, cache_versions
):
    user_reply = thread_reply_factory(other_user_private_thread, poster=user)

    other_user_private_thread.is_locked = True
    other_user_private_thread.save()

    user.group.can_hide_own_replies = CanHideOwnContent.YES
    user.group.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_hide_private_thread_post_permission(permissions, user_reply)


def test_check_hide_private_thread_post_permission_fails_if_post_is_locked(
    thread_reply_factory, user, other_user_private_thread, cache_versions
):
    user_reply = thread_reply_factory(
        other_user_private_thread, poster=user, is_locked=True
    )

    user.group.can_hide_own_replies = CanHideOwnContent.YES
    user.group.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_hide_private_thread_post_permission(permissions, user_reply)


def test_check_hide_private_thread_post_permission_passes_for_global_moderator_if_thread_is_locked(
    moderator, user_private_thread_reply, cache_versions
):
    user_private_thread_reply.thread.is_locked = True
    user_private_thread_reply.thread.save()

    permissions = UserPermissionsProxy(moderator, cache_versions)
    check_hide_private_thread_post_permission(permissions, user_private_thread_reply)


def test_check_hide_private_thread_post_permission_passes_for_category_moderator_if_thread_is_locked(
    user, user_private_thread_reply, cache_versions
):
    Moderator.objects.create(
        user=user,
        is_global=False,
        private_threads=True,
    )

    user_private_thread_reply.thread.is_locked = True
    user_private_thread_reply.thread.save()

    permissions = UserPermissionsProxy(user, cache_versions)
    check_hide_private_thread_post_permission(permissions, user_private_thread_reply)


def test_check_hide_private_thread_post_permission_passes_for_global_moderator_if_post_is_locked(
    moderator, user_private_thread_reply, cache_versions
):
    user_private_thread_reply.is_locked = True
    user_private_thread_reply.save()

    permissions = UserPermissionsProxy(moderator, cache_versions)
    check_hide_private_thread_post_permission(permissions, user_private_thread_reply)


def test_check_hide_private_thread_post_permission_passes_for_category_moderator_if_post_is_locked(
    user, user_private_thread_reply, cache_versions
):
    Moderator.objects.create(
        user=user,
        is_global=False,
        private_threads=True,
    )

    user_private_thread_reply.is_locked = True
    user_private_thread_reply.save()

    permissions = UserPermissionsProxy(user, cache_versions)
    check_hide_private_thread_post_permission(permissions, user_private_thread_reply)


def test_check_hide_private_thread_post_permission_passes_for_global_moderator_if_out_of_time(
    moderator, user_private_thread_reply, cache_versions
):
    moderator.group.own_replies_hide_time_limit = 1
    moderator.group.save()

    user_private_thread_reply.posted_at = user_private_thread_reply.posted_at.replace(
        year=2015
    )
    user_private_thread_reply.save()

    permissions = UserPermissionsProxy(moderator, cache_versions)
    check_hide_private_thread_post_permission(permissions, user_private_thread_reply)


def test_check_hide_private_thread_post_permission_passes_for_category_moderator_if_out_of_time(
    user, user_private_thread_reply, cache_versions
):
    Moderator.objects.create(
        user=user,
        is_global=False,
        private_threads=True,
    )

    user.group.own_replies_hide_time_limit = 1
    user.group.save()

    user_private_thread_reply.posted_at = user_private_thread_reply.posted_at.replace(
        year=2015
    )
    user_private_thread_reply.save()

    permissions = UserPermissionsProxy(user, cache_versions)
    check_hide_private_thread_post_permission(permissions, user_private_thread_reply)


def test_check_locked_private_thread_permission_passes_if_thread_is_open(
    user, cache_versions, thread
):
    permissions = UserPermissionsProxy(user, cache_versions)
    check_locked_private_thread_permission(permissions, thread)


def test_check_locked_private_thread_permission_passes_if_user_is_global_moderator(
    moderator, cache_versions, thread
):
    thread.is_locked = True
    thread.save()

    permissions = UserPermissionsProxy(moderator, cache_versions)
    check_locked_private_thread_permission(permissions, thread)


def test_check_locked_private_thread_permission_passes_if_user_is_private_threads_moderator(
    user, cache_versions, thread
):
    thread.is_locked = True
    thread.save()

    Moderator.objects.create(
        user=user,
        is_global=False,
        private_threads=True,
    )

    permissions = UserPermissionsProxy(user, cache_versions)
    check_locked_private_thread_permission(permissions, thread)


def test_check_locked_private_thread_permission_fails_if_user_is_not_moderator(
    user, cache_versions, thread
):
    thread.is_locked = True
    thread.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_locked_private_thread_permission(permissions, thread)


def test_check_private_threads_permission_passes_if_user_has_permission(
    user, cache_versions
):
    permissions = UserPermissionsProxy(user, cache_versions)
    check_private_threads_permission(permissions)


def test_check_private_threads_permission_fails_if_user_has_no_permission(
    user, registered_group, cache_versions
):
    registered_group.can_use_private_threads = PermissionValue.NO
    registered_group.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_private_threads_permission(permissions)


def test_check_private_threads_permission_fails_if_user_has_never_permission(
    user, registered_group, cache_versions
):
    registered_group.can_use_private_threads = PermissionValue.NEVER
    registered_group.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_private_threads_permission(permissions)


def test_check_private_threads_permission_fails_if_user_is_anonymous(
    anonymous_user, cache_versions
):
    permissions = UserPermissionsProxy(anonymous_user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_private_threads_permission(permissions)


def test_check_start_private_threads_permission_passes_if_user_has_permission(
    user, cache_versions
):
    permissions = UserPermissionsProxy(user, cache_versions)
    check_start_private_threads_permission(permissions)


def test_check_start_private_threads_permission_fails_if_user_has_no_permission(
    user, registered_group, cache_versions
):
    registered_group.can_start_private_threads = PermissionValue.NO
    registered_group.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_start_private_threads_permission(permissions)


def test_check_start_private_threads_permission_fails_if_user_has_never_permission(
    user, registered_group, cache_versions
):
    registered_group.can_start_private_threads = PermissionValue.NEVER
    registered_group.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_start_private_threads_permission(permissions)


def test_check_reply_private_thread_permission_passes(
    user, cache_versions, user_private_thread
):
    permissions = UserPermissionsProxy(user, cache_versions)
    check_reply_private_thread_permission(permissions, user_private_thread)


def test_check_reply_private_thread_permission_passes_global_moderator(
    moderator, cache_versions, private_thread
):
    permissions = UserPermissionsProxy(moderator, cache_versions)
    check_reply_private_thread_permission(permissions, private_thread)


def test_check_reply_private_thread_permission_fails_user_for_locked_thread(
    user, cache_versions, user_private_thread
):
    user_private_thread.is_locked = True
    user_private_thread.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_reply_private_thread_permission(permissions, user_private_thread)


def test_check_reply_private_thread_permission_passes_private_threads_moderator_for_locked_thread(
    user, cache_versions, user_private_thread
):
    user_private_thread.is_locked = True
    user_private_thread.save()

    Moderator.objects.create(
        user=user,
        is_global=False,
        private_threads=True,
    )

    permissions = UserPermissionsProxy(user, cache_versions)
    check_reply_private_thread_permission(permissions, user_private_thread)


def test_check_reply_private_thread_permission_passes_global_moderator_for_locked_thread(
    moderator, cache_versions, user_private_thread
):
    user_private_thread.is_locked = True
    user_private_thread.save()

    permissions = UserPermissionsProxy(moderator, cache_versions)
    check_reply_private_thread_permission(permissions, user_private_thread)


def test_check_reply_private_thread_permission_fails_for_private_thread_without_other_members(
    user, cache_versions, private_thread
):
    PrivateThreadMember.objects.create(thread=private_thread, user=user)

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_reply_private_thread_permission(permissions, private_thread)


def test_check_reply_private_thread_permission_fails_for_private_thread_without_members(
    user, cache_versions, private_thread
):
    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_reply_private_thread_permission(permissions, private_thread)


def test_check_reply_private_thread_permission_passes_private_threads_moderator_for_private_thread_without_members(
    user, cache_versions, private_thread
):
    Moderator.objects.create(
        user=user,
        is_global=False,
        private_threads=True,
    )

    permissions = UserPermissionsProxy(user, cache_versions)
    check_reply_private_thread_permission(permissions, private_thread)


def test_check_reply_private_thread_permission_passes_global_moderator_for_private_thread_without_members(
    moderator, cache_versions, private_thread
):
    permissions = UserPermissionsProxy(moderator, cache_versions)
    check_reply_private_thread_permission(permissions, private_thread)


def test_check_see_private_thread_permission_passes_if_user_has_permission(
    user, cache_versions, thread
):
    PrivateThreadMember.objects.create(thread=thread, user=user)

    permissions = UserPermissionsProxy(user, cache_versions)
    check_see_private_thread_permission(permissions, thread)


def test_check_see_private_thread_permission_fails_if_user_is_not_thread_member(
    user, cache_versions, thread
):
    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(Http404):
        check_see_private_thread_permission(permissions, thread)


def test_check_see_private_thread_permission_fails_user_if_thread_is_hidden(
    user, cache_versions, thread
):
    thread.is_hidden = True
    thread.save()

    PrivateThreadMember.objects.create(thread=thread, user=user)

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(Http404):
        check_see_private_thread_permission(permissions, thread)


def test_check_see_private_thread_permission_passes_user_if_their_thread_is_unapproved(
    user, cache_versions, user_thread
):
    user_thread.is_unapproved = True
    user_thread.save()

    PrivateThreadMember.objects.create(thread=user_thread, user=user)

    permissions = UserPermissionsProxy(user, cache_versions)
    check_see_private_thread_permission(permissions, user_thread)


def test_check_see_private_thread_permission_fails_user_if_other_user_thread_is_unapproved(
    user, cache_versions, thread
):
    thread.is_unapproved = True
    thread.save()

    PrivateThreadMember.objects.create(thread=thread, user=user)

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(Http404):
        check_see_private_thread_permission(permissions, thread)


def test_check_see_private_thread_permission_passes_if_moderator_has_permission(
    moderator, cache_versions, thread
):
    PrivateThreadMember.objects.create(thread=thread, user=moderator)

    permissions = UserPermissionsProxy(moderator, cache_versions)
    check_see_private_thread_permission(permissions, thread)


def test_check_see_private_thread_permission_fails_if_moderator_is_not_thread_member(
    moderator, cache_versions, thread
):
    permissions = UserPermissionsProxy(moderator, cache_versions)

    with pytest.raises(Http404):
        check_see_private_thread_permission(permissions, thread)


def test_check_see_private_thread_permission_passes_for_moderator_if_thread_is_hidden(
    moderator, user, cache_versions, thread
):
    thread.is_hidden = True
    thread.save()

    PrivateThreadMember.objects.create(thread=thread, user=user)

    permissions = UserPermissionsProxy(moderator, cache_versions)
    check_see_private_thread_permission(permissions, thread)


def test_check_see_private_thread_permission_passes_for_moderator_if_thread_is_unapproved(
    moderator, user, cache_versions, thread
):
    thread.is_unapproved = True
    thread.save()

    PrivateThreadMember.objects.create(thread=thread, user=user)

    permissions = UserPermissionsProxy(moderator, cache_versions)
    check_see_private_thread_permission(permissions, thread)


def test_check_see_private_thread_permission_passes_for_moderator_if_thread_has_unapproved_posts(
    moderator, user, cache_versions, thread
):
    thread.has_unapproved_posts = True
    thread.save()

    PrivateThreadMember.objects.create(thread=thread, user=user)

    permissions = UserPermissionsProxy(moderator, cache_versions)
    check_see_private_thread_permission(permissions, thread)


def test_check_see_private_thread_post_permission_passes_if_user_has_permission(
    user, cache_versions, thread, post
):
    PrivateThreadMember.objects.create(thread=thread, user=user)

    permissions = UserPermissionsProxy(user, cache_versions)
    check_see_private_thread_post_permission(permissions, thread, post)


def test_check_see_private_thread_post_permission_for_hidden_post_fails_if_user_is_poster(
    user, cache_versions, thread, user_reply
):
    user_reply.is_hidden = True
    user_reply.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_see_private_thread_post_permission(permissions, thread, user_reply)


def test_check_see_private_thread_post_permission_for_hidden_post_fails_if_user_is_not_poster(
    user, cache_versions, thread, other_user_reply
):
    other_user_reply.is_hidden = True
    other_user_reply.save()

    permissions = UserPermissionsProxy(user, cache_versions)

    with pytest.raises(PermissionDenied):
        check_see_private_thread_post_permission(permissions, thread, other_user_reply)


def test_check_see_private_thread_post_permission_for_hidden_post_passes_for_private_threads_moderator(
    user, cache_versions, thread, user_reply
):
    Moderator.objects.create(
        user=user,
        is_global=False,
        private_threads=True,
    )

    user_reply.is_hidden = True
    user_reply.save()

    permissions = UserPermissionsProxy(user, cache_versions)
    check_see_private_thread_post_permission(permissions, thread, user_reply)


def test_check_see_private_thread_post_permission_for_hidden_post_passes_for_global_moderator(
    moderator, cache_versions, thread, user_reply
):
    user_reply.is_hidden = True
    user_reply.save()

    permissions = UserPermissionsProxy(moderator, cache_versions)
    check_see_private_thread_post_permission(permissions, thread, user_reply)


def test_check_add_private_thread_members_permission_fails_if_user_is_not_owner(
    user_permissions_factory, user, other_user_private_thread
):
    with pytest.raises(PermissionDenied):
        check_add_private_thread_members_permission(
            user_permissions_factory(user),
            other_user_private_thread,
        )


def test_check_add_private_thread_members_permission_passes_for_thread_owner(
    user_permissions_factory, user, user_private_thread
):
    check_add_private_thread_members_permission(
        user_permissions_factory(user),
        user_private_thread,
    )


def test_check_add_private_thread_members_permission_passes_for_private_threads_moderator(
    user_permissions_factory, user, thread
):
    Moderator.objects.create(
        user=user,
        is_global=False,
        private_threads=True,
    )

    check_add_private_thread_members_permission(
        user_permissions_factory(user),
        thread,
    )


def test_check_add_private_thread_members_permission_passes_for_global_moderator(
    user_permissions_factory, moderator, thread
):
    check_add_private_thread_members_permission(
        user_permissions_factory(moderator),
        thread,
    )


def test_check_add_private_thread_members_permission_fails_if_user_is_not_owner_for_locked_thread(
    user_permissions_factory, user, other_user_private_thread
):
    other_user_private_thread.is_locked = True
    other_user_private_thread.save()

    with pytest.raises(PermissionDenied):
        check_add_private_thread_members_permission(
            user_permissions_factory(user),
            other_user_private_thread,
        )


def test_check_add_private_thread_members_permission_fails_for_thread_owner_for_locked_thread(
    user_permissions_factory, user, user_private_thread
):
    user_private_thread.is_locked = True
    user_private_thread.save()

    with pytest.raises(PermissionDenied):
        check_add_private_thread_members_permission(
            user_permissions_factory(user),
            user_private_thread,
        )


def test_check_add_private_thread_members_permission_passes_for_private_threads_moderator_for_locked_thread(
    user_permissions_factory, user, thread
):
    thread.is_locked = True
    thread.save()

    Moderator.objects.create(
        user=user,
        is_global=False,
        private_threads=True,
    )

    check_add_private_thread_members_permission(
        user_permissions_factory(user),
        thread,
    )


def test_check_add_private_thread_members_permission_passes_for_global_moderator_for_locked_thread(
    user_permissions_factory, moderator, thread
):
    thread.is_locked = True
    thread.save()

    check_add_private_thread_members_permission(
        user_permissions_factory(moderator),
        thread,
    )


def test_check_change_private_thread_owner_permission_passes_for_thread_owner(
    user_permissions_factory, user, user_private_thread
):
    check_change_private_thread_owner_permission(
        user_permissions_factory(user),
        user_private_thread,
    )


def test_check_change_private_thread_owner_permission_passes_for_moderator(
    user_permissions_factory, moderator, user_private_thread
):
    check_change_private_thread_owner_permission(
        user_permissions_factory(moderator),
        user_private_thread,
    )


def test_check_change_private_thread_owner_permission_fails_for_regular_member(
    user_permissions_factory, other_user, user_private_thread
):
    with pytest.raises(PermissionDenied):
        check_change_private_thread_owner_permission(
            user_permissions_factory(other_user),
            user_private_thread,
        )


def test_check_change_private_thread_owner_permission_fails_for_thread_owner_in_locked_thread(
    user_permissions_factory, user, user_private_thread
):
    user_private_thread.is_locked = True
    user_private_thread.save()

    with pytest.raises(PermissionDenied):
        check_change_private_thread_owner_permission(
            user_permissions_factory(user),
            user_private_thread,
        )


def test_check_change_private_thread_owner_permission_passes_for_moderator_in_locked_thread(
    user_permissions_factory, moderator, user_private_thread
):
    user_private_thread.is_locked = True
    user_private_thread.save()

    check_change_private_thread_owner_permission(
        user_permissions_factory(moderator),
        user_private_thread,
    )


def test_check_change_private_thread_owner_permission_fails_for_regular_member_in_locked_thread(
    user_permissions_factory, other_user, user_private_thread
):
    user_private_thread.is_locked = True
    user_private_thread.save()

    with pytest.raises(PermissionDenied):
        check_change_private_thread_owner_permission(
            user_permissions_factory(other_user),
            user_private_thread,
        )


def test_check_remove_private_thread_member_permission_passes_for_thread_owner_removing_thread_member(
    user_permissions_factory, user, other_user, user_private_thread
):
    check_remove_private_thread_member_permission(
        user_permissions_factory(user),
        user_private_thread,
        user_permissions_factory(other_user),
    )


def test_check_remove_private_thread_member_permission_passes_for_moderator_removing_thread_member(
    user_permissions_factory, moderator, other_user, user_private_thread
):
    check_remove_private_thread_member_permission(
        user_permissions_factory(moderator),
        user_private_thread,
        user_permissions_factory(other_user),
    )


def test_check_remove_private_thread_member_permission_fails_for_thread_owner_removing_moderator(
    user_permissions_factory, user, moderator, user_private_thread
):
    with pytest.raises(PermissionDenied):
        check_remove_private_thread_member_permission(
            user_permissions_factory(user),
            user_private_thread,
            user_permissions_factory(moderator),
        )


def test_check_remove_private_thread_member_permission_fails_for_thread_member(
    user_permissions_factory, user, other_user, user_private_thread
):
    with pytest.raises(PermissionDenied):
        check_remove_private_thread_member_permission(
            user_permissions_factory(other_user),
            user_private_thread,
            user_permissions_factory(user),
        )


def test_check_remove_private_thread_member_permission_fails_for_thread_owner_removing_thread_member_in_locked_thread(
    user_permissions_factory, user, other_user, user_private_thread
):
    user_private_thread.is_locked = True
    user_private_thread.save()

    with pytest.raises(PermissionDenied):
        check_remove_private_thread_member_permission(
            user_permissions_factory(user),
            user_private_thread,
            user_permissions_factory(other_user),
        )


def test_check_remove_private_thread_member_permission_passes_for_moderator_removing_thread_member_in_locked_thread(
    user_permissions_factory, moderator, other_user, user_private_thread
):
    check_remove_private_thread_member_permission(
        user_permissions_factory(moderator),
        user_private_thread,
        user_permissions_factory(other_user),
    )


def test_check_remove_private_thread_member_permission_fails_for_thread_owner_removing_moderator_in_locked_thread(
    user_permissions_factory, user, moderator, user_private_thread
):
    with pytest.raises(PermissionDenied):
        check_remove_private_thread_member_permission(
            user_permissions_factory(user),
            user_private_thread,
            user_permissions_factory(moderator),
        )


def test_check_remove_private_thread_member_permission_fails_for_thread_member_in_locked_thread(
    user_permissions_factory, user, other_user, user_private_thread
):
    with pytest.raises(PermissionDenied):
        check_remove_private_thread_member_permission(
            user_permissions_factory(other_user),
            user_private_thread,
            user_permissions_factory(user),
        )


def test_filter_private_threads_queryset_returns_nothing_for_anonymous_user(
    thread_factory, private_threads_category, anonymous_user, cache_versions
):
    thread_factory(private_threads_category)

    permissions = UserPermissionsProxy(anonymous_user, cache_versions)
    queryset = filter_private_threads_queryset(
        permissions, private_threads_category.thread_set
    )
    assert not queryset.exists()


def test_filter_private_threads_queryset_returns_thread_for_user_who_is_member(
    thread_factory, private_threads_category, user, cache_versions
):
    thread = thread_factory(private_threads_category)
    PrivateThreadMember.objects.create(thread=thread, user=user)

    permissions = UserPermissionsProxy(user, cache_versions)
    queryset = filter_private_threads_queryset(
        permissions, private_threads_category.thread_set
    )
    assert thread in list(queryset)


def test_filter_private_threads_queryset_returns_thread_for_moderator_who_is_member(
    thread_factory, private_threads_category, moderator, cache_versions
):
    thread = thread_factory(private_threads_category)
    PrivateThreadMember.objects.create(thread=thread, user=moderator)

    permissions = UserPermissionsProxy(moderator, cache_versions)
    queryset = filter_private_threads_queryset(
        permissions, private_threads_category.thread_set
    )
    assert thread in list(queryset)


def test_filter_private_threads_queryset_excludes_thread_user_is_not_member(
    thread_factory, private_threads_category, user, other_user, cache_versions
):
    thread = thread_factory(private_threads_category)
    PrivateThreadMember.objects.create(thread=thread, user=other_user)

    permissions = UserPermissionsProxy(user, cache_versions)
    queryset = filter_private_threads_queryset(
        permissions, private_threads_category.thread_set
    )
    assert not queryset.exists()


def test_filter_private_threads_queryset_excludes_thread_moderator_is_not_member(
    thread_factory, private_threads_category, moderator, other_user, cache_versions
):
    thread = thread_factory(private_threads_category)
    PrivateThreadMember.objects.create(thread=thread, user=other_user)

    permissions = UserPermissionsProxy(moderator, cache_versions)
    queryset = filter_private_threads_queryset(
        permissions, private_threads_category.thread_set
    )
    assert not queryset.exists()


def test_filter_private_threads_queryset_excludes_hidden_thread_started_by_user(
    thread_factory, private_threads_category, user, cache_versions
):
    thread = thread_factory(private_threads_category, starter=user, is_hidden=True)
    PrivateThreadMember.objects.create(thread=thread, user=user)

    permissions = UserPermissionsProxy(user, cache_versions)
    queryset = filter_private_threads_queryset(
        permissions, private_threads_category.thread_set
    )
    assert not queryset.exists()


def test_filter_private_threads_queryset_excludes_hidden_thread_started_by_other_user(
    thread_factory, private_threads_category, user, other_user, cache_versions
):
    thread = thread_factory(
        private_threads_category, starter=other_user, is_hidden=True
    )
    PrivateThreadMember.objects.create(thread=thread, user=user)

    permissions = UserPermissionsProxy(user, cache_versions)
    queryset = filter_private_threads_queryset(
        permissions, private_threads_category.thread_set
    )
    assert not queryset.exists()


def test_filter_private_threads_queryset_shows_hidden_thread_to_moderator(
    thread_factory, private_threads_category, moderator, user, cache_versions
):
    thread = thread_factory(private_threads_category, starter=user, is_hidden=True)
    PrivateThreadMember.objects.create(thread=thread, user=user)

    permissions = UserPermissionsProxy(moderator, cache_versions)
    queryset = filter_private_threads_queryset(
        permissions, private_threads_category.thread_set
    )
    assert queryset.exists()


def test_filter_private_threads_queryset_shows_unapproved_thread_to_thread_starter(
    thread_factory, private_threads_category, user, cache_versions
):
    thread = thread_factory(private_threads_category, starter=user, is_unapproved=True)
    PrivateThreadMember.objects.create(thread=thread, user=user)

    permissions = UserPermissionsProxy(user, cache_versions)
    queryset = filter_private_threads_queryset(
        permissions, private_threads_category.thread_set
    )
    assert queryset.exists()


def test_filter_private_threads_queryset_doesnt_show_unapproved_thread_to_other_user(
    thread_factory, private_threads_category, user, other_user, cache_versions
):
    thread = thread_factory(
        private_threads_category, starter=other_user, is_unapproved=True
    )
    PrivateThreadMember.objects.create(thread=thread, user=user)

    permissions = UserPermissionsProxy(user, cache_versions)
    queryset = filter_private_threads_queryset(
        permissions, private_threads_category.thread_set
    )
    assert not queryset.exists()


def test_filter_private_threads_queryset_shows_unapproved_thread_to_moderator(
    thread_factory, private_threads_category, moderator, user, cache_versions
):
    thread = thread_factory(private_threads_category, starter=user, is_unapproved=True)
    PrivateThreadMember.objects.create(thread=thread, user=user)

    permissions = UserPermissionsProxy(moderator, cache_versions)
    queryset = filter_private_threads_queryset(
        permissions, private_threads_category.thread_set
    )
    assert queryset.exists()


def test_filter_private_threads_queryset_doesnt_show_thread_with_unapproved_posts_to_user(
    thread_factory, private_threads_category, user, cache_versions
):
    thread_factory(private_threads_category, starter=user, has_unapproved_posts=True)

    permissions = UserPermissionsProxy(user, cache_versions)
    queryset = filter_private_threads_queryset(
        permissions, private_threads_category.thread_set
    )
    assert not queryset.exists()


def test_filter_private_threads_queryset_shows_thread_with_unapproved_posts_to_moderator(
    thread_factory, private_threads_category, moderator, user, cache_versions
):
    thread = thread_factory(
        private_threads_category, starter=user, has_unapproved_posts=True
    )
    PrivateThreadMember.objects.create(thread=thread, user=user)

    permissions = UserPermissionsProxy(moderator, cache_versions)
    queryset = filter_private_threads_queryset(
        permissions, private_threads_category.thread_set
    )
    assert queryset.exists()


def test_filter_private_threads_posts_queryset_shows_user_post_to_moderator(
    user_permissions_factory,
    thread_factory,
    thread_reply_factory,
    private_threads_category,
    moderator,
    user,
):
    thread = thread_factory(
        private_threads_category, starter=user, has_unapproved_posts=True
    )
    post = thread_reply_factory(thread, poster=user)

    permissions = user_permissions_factory(moderator)
    queryset = filter_private_threads_posts_queryset(
        permissions, private_threads_category.post_set
    )

    assert post in list(queryset)


def test_filter_private_threads_posts_queryset_shows_unapproved_user_post_to_moderator(
    user_permissions_factory,
    thread_factory,
    thread_reply_factory,
    private_threads_category,
    moderator,
    user,
):
    thread = thread_factory(
        private_threads_category, starter=user, has_unapproved_posts=True
    )
    post = thread_reply_factory(thread, poster=user, is_unapproved=True)

    permissions = user_permissions_factory(moderator)
    queryset = filter_private_threads_posts_queryset(
        permissions, private_threads_category.post_set
    )

    assert post in list(queryset)


def test_filter_private_threads_posts_queryset_shows_hidden_user_post_to_moderator(
    user_permissions_factory,
    thread_factory,
    thread_reply_factory,
    private_threads_category,
    moderator,
    user,
):
    thread = thread_factory(
        private_threads_category, starter=user, has_unapproved_posts=True
    )
    post = thread_reply_factory(thread, poster=user, is_hidden=True)

    permissions = user_permissions_factory(moderator)
    queryset = filter_private_threads_posts_queryset(
        permissions, private_threads_category.post_set
    )

    assert post in list(queryset)


def test_filter_private_threads_posts_queryset_shows_user_post_to_user(
    user_permissions_factory,
    thread_factory,
    thread_reply_factory,
    private_threads_category,
    user,
):
    thread = thread_factory(
        private_threads_category, starter=user, has_unapproved_posts=True
    )
    post = thread_reply_factory(thread, poster=user)

    permissions = user_permissions_factory(user)
    queryset = filter_private_threads_posts_queryset(
        permissions, private_threads_category.post_set
    )

    assert post in list(queryset)


def test_filter_private_threads_posts_queryset_shows_unapproved_user_post_to_user(
    user_permissions_factory,
    thread_factory,
    thread_reply_factory,
    private_threads_category,
    user,
):
    thread = thread_factory(
        private_threads_category, starter=user, has_unapproved_posts=True
    )
    post = thread_reply_factory(thread, poster=user, is_unapproved=True)

    permissions = user_permissions_factory(user)
    queryset = filter_private_threads_posts_queryset(
        permissions, private_threads_category.post_set
    )

    assert post in list(queryset)


def test_filter_private_threads_posts_queryset_doesnt_show_hidden_user_post_to_user(
    user_permissions_factory,
    thread_factory,
    thread_reply_factory,
    private_threads_category,
    user,
):
    thread = thread_factory(
        private_threads_category, starter=user, has_unapproved_posts=True
    )
    post = thread_reply_factory(thread, poster=user, is_hidden=True)

    permissions = user_permissions_factory(user)
    queryset = filter_private_threads_posts_queryset(
        permissions, private_threads_category.post_set
    )

    assert post not in list(queryset)


def test_filter_private_threads_posts_queryset_shows_other_user_post_to_user(
    user_permissions_factory,
    thread_factory,
    thread_reply_factory,
    private_threads_category,
    user,
    other_user,
):
    thread = thread_factory(
        private_threads_category, starter=user, has_unapproved_posts=True
    )
    post = thread_reply_factory(thread, poster=other_user)

    permissions = user_permissions_factory(user)
    queryset = filter_private_threads_posts_queryset(
        permissions, private_threads_category.post_set
    )

    assert post in list(queryset)


def test_filter_private_threads_posts_queryset_doesnt_show_unapproved_other_user_post_to_user(
    user_permissions_factory,
    thread_factory,
    thread_reply_factory,
    private_threads_category,
    user,
    other_user,
):
    thread = thread_factory(
        private_threads_category, starter=user, has_unapproved_posts=True
    )
    post = thread_reply_factory(thread, poster=other_user, is_unapproved=True)

    permissions = user_permissions_factory(user)
    queryset = filter_private_threads_posts_queryset(
        permissions, private_threads_category.post_set
    )

    assert post not in list(queryset)


def test_filter_private_threads_posts_queryset_doesnt_show_hidden_other_user_post_to_user(
    user_permissions_factory,
    thread_factory,
    thread_reply_factory,
    private_threads_category,
    user,
    other_user,
):
    thread = thread_factory(
        private_threads_category, starter=user, has_unapproved_posts=True
    )
    post = thread_reply_factory(thread, poster=other_user, is_hidden=True)

    permissions = user_permissions_factory(user)
    queryset = filter_private_threads_posts_queryset(
        permissions, private_threads_category.post_set
    )

    assert post not in list(queryset)


def test_filter_private_threads_posts_queryset_shows_deleted_user_post_to_user(
    user_permissions_factory,
    thread_factory,
    thread_reply_factory,
    private_threads_category,
    user,
):
    thread = thread_factory(
        private_threads_category, starter=user, has_unapproved_posts=True
    )
    post = thread_reply_factory(thread, poster="Deleted")

    permissions = user_permissions_factory(user)
    queryset = filter_private_threads_posts_queryset(
        permissions, private_threads_category.post_set
    )

    assert post in list(queryset)


def test_filter_private_threads_posts_queryset_doesnt_show_unapproved_deleted_user_post_to_user(
    user_permissions_factory,
    thread_factory,
    thread_reply_factory,
    private_threads_category,
    user,
):
    thread = thread_factory(
        private_threads_category, starter=user, has_unapproved_posts=True
    )
    post = thread_reply_factory(thread, poster="Deleted", is_unapproved=True)

    permissions = user_permissions_factory(user)
    queryset = filter_private_threads_posts_queryset(
        permissions, private_threads_category.post_set
    )

    assert post not in list(queryset)


def test_filter_private_threads_posts_queryset_doesnt_show_hidden_deleted_user_post_to_user(
    user_permissions_factory,
    thread_factory,
    thread_reply_factory,
    private_threads_category,
    user,
):
    thread = thread_factory(
        private_threads_category, starter=user, has_unapproved_posts=True
    )
    post = thread_reply_factory(thread, poster="Deleted", is_hidden=True)

    permissions = user_permissions_factory(user)
    queryset = filter_private_threads_posts_queryset(
        permissions, private_threads_category.post_set
    )

    assert post not in list(queryset)


def test_filter_private_thread_posts_queryset_returns_approved_posts(
    user, cache_versions, thread
):
    permissions = UserPermissionsProxy(user, cache_versions)
    queryset = filter_private_thread_posts_queryset(
        permissions, thread, thread.post_set
    )

    assert queryset.exists()


def test_filter_private_thread_posts_queryset_returns_hidden_posts(
    thread_reply_factory, user, cache_versions, thread
):
    post = thread_reply_factory(thread, is_hidden=True)

    permissions = UserPermissionsProxy(user, cache_versions)
    queryset = filter_private_thread_posts_queryset(
        permissions, thread, thread.post_set
    )

    assert post in queryset.all()


def test_filter_private_thread_posts_queryset_excludes_unapproved_posts(
    thread_reply_factory, user, cache_versions, thread
):
    post = thread_reply_factory(thread, is_unapproved=True)

    permissions = UserPermissionsProxy(user, cache_versions)
    queryset = filter_private_thread_posts_queryset(
        permissions, thread, thread.post_set
    )

    assert post not in queryset.all()


def test_filter_private_thread_posts_queryset_returns_unapproved_posts_for_moderator(
    thread_reply_factory, moderator, cache_versions, thread
):
    post = thread_reply_factory(thread, is_unapproved=True)

    permissions = UserPermissionsProxy(moderator, cache_versions)
    queryset = filter_private_thread_posts_queryset(
        permissions, thread, thread.post_set
    )

    assert post in queryset.all()


def test_filter_private_thread_posts_queryset_returns_unapproved_posts_for_poster(
    thread_reply_factory, user, cache_versions, thread
):
    post = thread_reply_factory(thread, poster=user, is_unapproved=True)

    permissions = UserPermissionsProxy(user, cache_versions)
    queryset = filter_private_thread_posts_queryset(
        permissions, thread, thread.post_set
    )

    assert post in queryset.all()
