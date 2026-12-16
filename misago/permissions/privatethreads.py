from math import ceil

from django.core.exceptions import PermissionDenied
from django.db.models import Q, QuerySet
from django.http import Http404
from django.utils import timezone
from django.utils.translation import npgettext, pgettext

from ..privatethreads.models import PrivateThreadMember
from ..threads.models import Post, Thread
from .enums import CanEditOwnContent, CanHideOwnContent
from .hooks import (
    check_add_private_thread_members_permission_hook,
    check_change_private_thread_owner_permission_hook,
    check_edit_private_thread_permission_hook,
    check_edit_private_thread_post_permission_hook,
    check_hide_private_thread_permission_hook,
    check_hide_private_thread_post_permission_hook,
    check_locked_private_thread_permission_hook,
    check_private_threads_permission_hook,
    check_remove_private_thread_member_permission_hook,
    check_reply_private_thread_permission_hook,
    check_see_private_thread_permission_hook,
    check_see_private_thread_post_permission_hook,
    check_start_private_threads_permission_hook,
    filter_private_thread_events_queryset_hook,
    filter_private_thread_posts_queryset_hook,
    filter_private_threads_posts_queryset_hook,
    filter_private_threads_queryset_hook,
)
from .proxy import UserPermissionsProxy


def check_private_threads_permission(permissions: UserPermissionsProxy):
    check_private_threads_permission_hook(
        _check_private_threads_permission_action, permissions
    )


def _check_private_threads_permission_action(permissions: UserPermissionsProxy):
    if permissions.user.is_anonymous:
        raise PermissionDenied(
            pgettext(
                "private threads permission error",
                "You must be signed in to use private threads.",
            )
        )

    if not permissions.can_use_private_threads:
        raise PermissionDenied(
            pgettext(
                "private threads permission error",
                "You can't use private threads.",
            )
        )


def check_start_private_threads_permission(permissions: UserPermissionsProxy):
    check_start_private_threads_permission_hook(
        _check_start_private_threads_permission_action, permissions
    )


def _check_start_private_threads_permission_action(permissions: UserPermissionsProxy):
    if not permissions.can_start_private_threads:
        raise PermissionDenied(
            pgettext(
                "private threads permission error",
                "You can't start new private threads.",
            )
        )


def check_see_private_thread_permission(
    permissions: UserPermissionsProxy, thread: Thread
):
    check_see_private_thread_permission_hook(
        _check_see_private_thread_permission_action, permissions, thread
    )


def _check_see_private_thread_permission_action(
    permissions: UserPermissionsProxy, thread: Thread
):
    if permissions.is_private_threads_moderator and (
        thread.is_hidden or thread.is_unapproved or thread.has_unapproved_posts
    ):
        return

    if permissions.user.id not in thread.private_thread_member_ids:
        raise Http404()

    if thread.is_hidden:
        raise Http404()

    if thread.is_unapproved and (
        not thread.starter_id or permissions.user.id != thread.starter_id
    ):
        raise Http404()


def check_locked_private_thread_permission(
    permissions: UserPermissionsProxy, thread: Thread
):
    check_locked_private_thread_permission_hook(
        _check_locked_private_thread_permission_action,
        permissions,
        thread,
    )


def _check_locked_private_thread_permission_action(
    permissions: UserPermissionsProxy, thread: Thread
):
    if thread.is_locked and not permissions.is_private_threads_moderator:
        raise PermissionDenied(
            pgettext(
                "threads permission error",
                "This thread is locked.",
            )
        )


def check_reply_private_thread_permission(
    permissions: UserPermissionsProxy, thread: Thread
):
    check_reply_private_thread_permission_hook(
        _check_reply_private_thread_permission_action, permissions, thread
    )


def _check_reply_private_thread_permission_action(
    permissions: UserPermissionsProxy, thread: Thread
):
    if permissions.is_private_threads_moderator:
        return

    check_locked_private_thread_permission(permissions, thread)

    if len(thread.private_thread_member_ids) < 2:
        raise PermissionDenied(
            pgettext(
                "private thread reply permission error",
                "You can't reply to a private thread without other members.",
            )
        )


def check_edit_private_thread_permission(
    permissions: UserPermissionsProxy, thread: Thread
):
    check_edit_private_thread_permission_hook(
        _check_edit_private_thread_permission_action, permissions, thread
    )


def _check_edit_private_thread_permission_action(
    permissions: UserPermissionsProxy, thread: Thread
):
    if permissions.is_private_threads_moderator:
        return

    check_locked_private_thread_permission(permissions, thread)

    if thread.private_thread_owner_id != permissions.user.id:
        raise PermissionDenied(
            pgettext(
                "threads permission error",
                "You can't edit other users' threads.",
            )
        )

    if not permissions.can_edit_own_threads:
        raise PermissionDenied(
            pgettext(
                "threads permission error",
                "You can't edit threads.",
            )
        )

    if (
        permissions.can_edit_own_threads == CanEditOwnContent.YES_IF_NO_REPLIES
        and thread.first_post_id != thread.last_post_id
    ):
        raise PermissionDenied(
            pgettext(
                "threads permission error",
                "You can't edit threads with replies.",
            )
        )

    time_limit = permissions.own_threads_edit_time_limit * 60

    if time_limit and (timezone.now() - thread.started_at).total_seconds() > time_limit:
        if time_limit >= 86400:
            days = ceil(time_limit / 86400)
            raise PermissionDenied(
                npgettext(
                    "threads permission error",
                    "You can't edit threads older than %(days)s day.",
                    "You can't edit threads older than %(days)s days.",
                    days,
                )
                % {"days": days}
            )

        if time_limit >= 90 * 60:
            hours = ceil(time_limit / 3600)
            raise PermissionDenied(
                npgettext(
                    "threads permission error",
                    "You can't edit threads older than %(hours)s hour.",
                    "You can't edit threads older than %(hours)s hours.",
                    hours,
                )
                % {"hours": hours}
            )

        minutes = ceil(time_limit / 60)
        raise PermissionDenied(
            npgettext(
                "threads permission error",
                "You can't edit threads older than %(minutes)s minute.",
                "You can't edit threads older than %(minutes)s minutes.",
                minutes,
            )
            % {"minutes": minutes}
        )


def check_see_private_thread_post_permission(
    permissions: UserPermissionsProxy, thread: Thread, post: Post
):
    check_see_private_thread_post_permission_hook(
        _check_see_private_thread_post_permission_action, permissions, thread, post
    )


def _check_see_private_thread_post_permission_action(
    permissions: UserPermissionsProxy, thread: Thread, post: Post
):
    if not permissions.is_private_threads_moderator and post.is_hidden:
        raise PermissionDenied(
            pgettext(
                "threads permission error",
                "You can't see this post's contents.",
            )
        )


def check_edit_private_thread_post_permission(
    permissions: UserPermissionsProxy, thread: Thread, post: Post
):
    check_edit_private_thread_post_permission_hook(
        _check_edit_private_thread_post_permission_action, permissions, thread, post
    )


def _check_edit_private_thread_post_permission_action(
    permissions: UserPermissionsProxy, thread: Thread, post: Post
):
    if permissions.is_private_threads_moderator:
        return

    check_locked_private_thread_permission(permissions, thread)

    user_id = permissions.user.id
    is_poster = user_id and post.poster_id and post.poster_id == user_id

    if not is_poster:
        raise PermissionDenied(
            pgettext(
                "threads permission error",
                "You can't edit other users' posts.",
            )
        )

    if not permissions.can_edit_own_posts:
        raise PermissionDenied(
            pgettext(
                "threads permission error",
                "You can't edit posts.",
            )
        )

    if (
        permissions.can_edit_own_posts == CanEditOwnContent.YES_IF_NO_REPLIES
        and post.id < post.thread.last_post_id
    ):
        raise PermissionDenied(
            pgettext(
                "threads permission error",
                "You can't edit posts with replies.",
            )
        )

    if post.is_hidden:
        raise PermissionDenied(
            pgettext(
                "threads permission error",
                "You can't edit hidden posts.",
            )
        )

    if post.is_locked:
        raise PermissionDenied(
            pgettext(
                "threads permission error",
                "You can't edit locked posts.",
            )
        )

    time_limit = permissions.own_posts_edit_time_limit * 60

    if time_limit and (timezone.now() - post.posted_at).total_seconds() > time_limit:
        if time_limit >= 86400:
            days = ceil(time_limit / 86400)
            raise PermissionDenied(
                npgettext(
                    "threads permission error",
                    "You can't edit posts older than %(days)s day.",
                    "You can't edit posts older than %(days)s days.",
                    days,
                )
                % {"days": days}
            )

        if time_limit >= 90 * 60:
            hours = ceil(time_limit / 3600)
            raise PermissionDenied(
                npgettext(
                    "threads permission error",
                    "You can't edit posts older than %(hours)s hour.",
                    "You can't edit posts older than %(hours)s hours.",
                    hours,
                )
                % {"hours": hours}
            )

        minutes = ceil(time_limit / 60)
        raise PermissionDenied(
            npgettext(
                "threads permission error",
                "You can't edit posts older than %(minutes)s minute.",
                "You can't edit posts older than %(minutes)s minutes.",
                minutes,
            )
            % {"minutes": minutes}
        )


def check_hide_private_thread_permission(
    permissions: UserPermissionsProxy, thread: Thread
):
    check_hide_private_thread_permission_hook(
        _check_hide_private_thread_permission_action, permissions, thread
    )


def _check_hide_private_thread_permission_action(
    permissions: UserPermissionsProxy, thread: Thread
):
    if permissions.is_private_threads_moderator:
        return

    check_locked_private_thread_permission(permissions, thread)

    if thread.private_thread_owner_id != permissions.user.id:
        raise PermissionDenied(
            pgettext(
                "threads permission error",
                "You can't hide other users' threads.",
            )
        )

    if not permissions.can_hide_own_threads:
        raise PermissionDenied(
            pgettext(
                "threads permission error",
                "You can't hide threads.",
            )
        )

    if (
        permissions.can_hide_own_threads == CanHideOwnContent.YES_IF_NO_REPLIES
        and thread.first_post_id != thread.last_post_id
    ):
        raise PermissionDenied(
            pgettext(
                "threads permission error",
                "You can't hide threads with replies.",
            )
        )

    time_limit = permissions.own_threads_hide_time_limit * 60

    if time_limit and (timezone.now() - thread.started_at).total_seconds() > time_limit:
        if time_limit >= 86400:
            days = ceil(time_limit / 86400)
            raise PermissionDenied(
                npgettext(
                    "threads permission error",
                    "You can't hide threads older than %(days)s day.",
                    "You can't hide threads older than %(days)s days.",
                    days,
                )
                % {"days": days}
            )

        if time_limit >= 90 * 60:
            hours = ceil(time_limit / 3600)
            raise PermissionDenied(
                npgettext(
                    "threads permission error",
                    "You can't hide threads older than %(hours)s hour.",
                    "You can't hide threads older than %(hours)s hours.",
                    hours,
                )
                % {"hours": hours}
            )

        minutes = ceil(time_limit / 60)
        raise PermissionDenied(
            npgettext(
                "threads permission error",
                "You can't hide threads older than %(minutes)s minute.",
                "You can't hide threads older than %(minutes)s minutes.",
                minutes,
            )
            % {"minutes": minutes}
        )


def check_hide_private_thread_post_permission(
    permissions: UserPermissionsProxy, post: Post
):
    check_hide_private_thread_post_permission_hook(
        _check_hide_private_thread_post_permission_action, permissions, post
    )


def _check_hide_private_thread_post_permission_action(
    permissions: UserPermissionsProxy, post: Post
):
    if permissions.is_private_threads_moderator:
        return

    check_locked_private_thread_permission(permissions, post.thread)

    user_id = permissions.user.id
    is_poster = user_id and post.poster_id and post.poster_id == user_id

    if not is_poster:
        raise PermissionDenied(
            pgettext(
                "threads permission error",
                "You can't hide other users' posts.",
            )
        )

    if not permissions.can_hide_own_replies:
        raise PermissionDenied(
            pgettext(
                "threads permission error",
                "You can't hide posts.",
            )
        )

    if (
        permissions.can_hide_own_replies == CanHideOwnContent.YES_IF_NO_REPLIES
        and post.id < post.thread.last_post_id
    ):
        raise PermissionDenied(
            pgettext(
                "threads permission error",
                "You can't hide posts with replies.",
            )
        )

    if post.is_locked:
        raise PermissionDenied(
            pgettext(
                "threads permission error",
                "You can't hide locked posts.",
            )
        )

    time_limit = permissions.own_replies_hide_time_limit * 60

    if time_limit and (timezone.now() - post.posted_at).total_seconds() > time_limit:
        if time_limit >= 86400:
            days = ceil(time_limit / 86400)
            raise PermissionDenied(
                npgettext(
                    "threads permission error",
                    "You can't hide posts older than %(days)s day.",
                    "You can't hide posts older than %(days)s days.",
                    days,
                )
                % {"days": days}
            )

        if time_limit >= 90 * 60:
            hours = ceil(time_limit / 3600)
            raise PermissionDenied(
                npgettext(
                    "threads permission error",
                    "You can't hide posts older than %(hours)s hour.",
                    "You can't hide posts older than %(hours)s hours.",
                    hours,
                )
                % {"hours": hours}
            )

        minutes = ceil(time_limit / 60)
        raise PermissionDenied(
            npgettext(
                "threads permission error",
                "You can't hide posts older than %(minutes)s minute.",
                "You can't hide posts older than %(minutes)s minutes.",
                minutes,
            )
            % {"minutes": minutes}
        )


def check_add_private_thread_members_permission(
    permissions: UserPermissionsProxy,
    thread: Thread,
):
    check_add_private_thread_members_permission_hook(
        _check_add_private_thread_members_permission_action,
        permissions,
        thread,
    )


def _check_add_private_thread_members_permission_action(
    permissions: UserPermissionsProxy,
    thread: Thread,
):
    if permissions.is_private_threads_moderator:
        return

    check_locked_private_thread_permission(permissions, thread)

    if permissions.user.id != thread.private_thread_owner_id:
        raise PermissionDenied(
            pgettext(
                "add private thread members permission error",
                "You can't add members to this thread.",
            )
        )


def check_change_private_thread_owner_permission(
    permissions: UserPermissionsProxy, thread: Thread
):
    check_change_private_thread_owner_permission_hook(
        _check_change_private_thread_owner_permission_action, permissions, thread
    )


def _check_change_private_thread_owner_permission_action(
    permissions: UserPermissionsProxy, thread: Thread
):
    if permissions.is_private_threads_moderator:
        return

    check_locked_private_thread_permission(permissions, thread)

    if permissions.user.id != thread.private_thread_owner_id:
        raise PermissionDenied(
            pgettext(
                "change private thread owner permission error",
                "You can't change this thread's owner.",
            )
        )


def check_remove_private_thread_member_permission(
    permissions: UserPermissionsProxy,
    thread: Thread,
    member_permissions: UserPermissionsProxy,
):
    check_remove_private_thread_member_permission_hook(
        _check_remove_private_thread_member_permission_action,
        permissions,
        thread,
        member_permissions,
    )


def _check_remove_private_thread_member_permission_action(
    permissions: UserPermissionsProxy,
    thread: Thread,
    member_permissions: UserPermissionsProxy,
):
    if permissions.is_private_threads_moderator:
        return

    check_locked_private_thread_permission(permissions, thread)

    if permissions.user.id != thread.private_thread_owner_id:
        raise PermissionDenied(
            pgettext(
                "remove private thread member permission error",
                "You can't remove this member.",
            )
        )

    if member_permissions.is_private_threads_moderator:
        raise PermissionDenied(
            pgettext(
                "remove private thread member permission error",
                "This member is a moderator. You can't remove them.",
            )
        )


def filter_private_threads_queryset(
    permissions: UserPermissionsProxy, queryset: QuerySet
) -> QuerySet:
    return filter_private_threads_queryset_hook(
        _filter_private_threads_queryset_action, permissions, queryset
    )


def _filter_private_threads_queryset_action(
    permissions: UserPermissionsProxy, queryset: QuerySet
) -> QuerySet:
    if permissions.user.is_anonymous:
        return queryset.none()

    member_threads = PrivateThreadMember.objects.filter(user=permissions.user).values(
        "thread_id"
    )

    if permissions.is_private_threads_moderator:
        return queryset.filter(
            Q(id__in=member_threads)
            | Q(is_hidden=True)
            | Q(is_unapproved=True)
            | Q(has_unapproved_posts=True)
        )

    return queryset.filter(
        id__in=member_threads,
        is_hidden=False,
    ).filter(Q(is_unapproved=False) | Q(starter=permissions.user))


def filter_private_threads_posts_queryset(
    permissions: UserPermissionsProxy, queryset: QuerySet
) -> QuerySet:
    return filter_private_threads_posts_queryset_hook(
        _filter_private_threads_posts_queryset_action, permissions, queryset
    )


def _filter_private_threads_posts_queryset_action(
    permissions: UserPermissionsProxy, queryset: QuerySet
) -> QuerySet:
    if permissions.is_private_threads_moderator:
        return queryset.all()

    return queryset.filter(is_hidden=False).filter(
        Q(is_unapproved=False) | Q(poster=permissions.user)
    )


def filter_private_thread_posts_queryset(
    permissions: UserPermissionsProxy,
    thread: Thread,
    queryset: QuerySet,
) -> QuerySet:
    return filter_private_thread_posts_queryset_hook(
        _filter_private_thread_posts_queryset_action, permissions, thread, queryset
    )


def _filter_private_thread_posts_queryset_action(
    permissions: UserPermissionsProxy,
    thread: Thread,
    queryset: QuerySet,
) -> QuerySet:
    if permissions.is_private_threads_moderator:
        return queryset.all()

    if permissions.user.is_authenticated:
        return queryset.filter(Q(is_unapproved=False) | Q(poster=permissions.user))

    return queryset.filter(is_unapproved=False)


def filter_private_thread_events_queryset(
    permissions: UserPermissionsProxy,
    thread: Thread,
    queryset: QuerySet,
) -> QuerySet:
    return filter_private_thread_events_queryset_hook(
        _filter_private_thread_events_queryset_action, permissions, thread, queryset
    )


def _filter_private_thread_events_queryset_action(
    permissions: UserPermissionsProxy,
    thread: Thread,
    queryset: QuerySet,
) -> QuerySet:
    if permissions.is_private_threads_moderator:
        return queryset.all()

    return queryset.filter(is_hidden=False)
