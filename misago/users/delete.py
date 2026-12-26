from typing import Any

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q

from ..attachments.delete import delete_users_attachments
from ..categories.models import Category
from ..categories.synchronize import synchronize_category
from ..likes.models import Like
from ..likes.synchronize import synchronize_post_likes
from ..notifications.models import Notification, WatchedThread
from ..postedits.models import PostEdit
from ..threadevents.models import ThreadEvent
from ..threads.hide import hide_post, hide_thread
from ..threads.models import Post, Thread
from ..threads.utils import remove_private_threads_without_members
from .anonymize import anonymize_user_data
from .avatars import delete_avatar
from .enums import DeleteUserContentAction
from .hooks import (
    delete_user_hook,
)

User = get_user_model()

__all__ = ["delete_user"]


def delete_user(
    user: User,
    content_action: DeleteUserContentAction,
    anonymous_username: str | None,
    *,
    context: dict[str, Any] | None = None,
):
    with transaction.atomic():
        user.lock()

        if anonymous_username:
            anonymize_user_data(user, anonymous_username, context=context)

        delete_user_hook(
            _delete_user_action,
            user,
            content_action,
            context=context,
        )


def _delete_user_action(
    user: User,
    content_action: DeleteUserContentAction,
    *,
    context: dict[str, Any] | None = None,
):
    if content_action == DeleteUserContentAction.DELETE:
        delete_user_content(user)
    elif content_action == DeleteUserContentAction.HIDE:
        hide_user_content(user)

    delete_avatar(user)
    delete_user_account(user)
    remove_private_threads_without_members(user)

    user.delete()


def delete_user_content(user: User):
    delete_user_data(user)
    delete_user_threads(user)


def hide_user_content(user: User):

    categories_to_sync = set()

    threads = profile.thread_set.select_related("category", "first_post").filter(
        is_hidden=False
    )
    for thread in threads.iterator(chunk_size=50):
        categories_to_sync.add(thread.category_id)
        hide_thread(thread, user)

    posts = profile.post_set.select_related(
        "category", "thread", "thread__category"
    ).filter(is_hidden=False)
    for post in posts.iterator(chunk_size=50):
        categories_to_sync.add(post.category_id)
        hide_post(post, user, request=None)
        synchronize_thread(post.thread)

    categories = Category.objects.filter(id__in=categories_to_sync)
    for category in categories.iterator():
        synchronize_category(category)


def delete_user_threads(user, **kwargs):
    delete_users_attachments([user])

    recount_categories = set()
    recount_threads = set()

    Notification.objects.filter(Q(thread__starter=user) | Q(post__poster=user)).delete()

    ThreadEvent.objects.filter(actor=user).delete()
    ThreadEvent.objects.content_object(user).clear_content_objects()

    WatchedThread.objects.filter(thread__starter=user).delete()

    liked_posts = Post.objects.filter(
        id__in=Like.objects.filter(user=user).values("post_id"),
    )
    for post in liked_posts.iterator(chunk_size=50):
        synchronize_post_likes(post, Like.objects.exclude(user=user))

    PostEdit.objects.filter(user=user).delete()
    Like.objects.filter(user=user).delete()

    for thread in user.thread_set.iterator(chunk_size=50):
        recount_categories.add(thread.category_id)
        with transaction.atomic():
            thread.delete()

    for post in Post.objects.filter(poster=user).iterator(chunk_size=50):
        with transaction.atomic():
            post.delete()

    if recount_threads:
        changed_threads_qs = Thread.objects.filter(id__in=recount_threads)
        for thread in changed_threads_qs.iterator(chunk_size=50):
            synchronize_thread(thread)

    if recount_categories:
        for category in Category.objects.filter(id__in=recount_categories):
            synchronize_category(category)


def delete_user_data(user):
    Notification.objects.filter(Q(user=user) | Q(actor=user)).delete()
    WatchedThread.objects.filter(user=user).delete()


def delete_user_account(user):
    Notification.objects.filter(actor=user).update(actor=None)
    Notification.objects.filter(user=user).delete()
    WatchedThread.objects.filter(user=user).delete()
