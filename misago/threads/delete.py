from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.db.models import Q
from django.http import HttpRequest

from ..attachments.delete import delete_users_attachments
from ..attachments.models import Attachment
from ..categories.models import Category
from ..categories.synchronize import synchronize_category
from ..likes.models import Like
from ..likes.synchronize import synchronize_post_likes
from ..notifications.models import Notification, WatchedThread
from ..polls.models import Poll, PollVote
from ..postedits.models import PostEdit
from ..postgres.delete import delete_all, delete_one
from ..privatethreads.models import PrivateThreadMember
from ..readtracker.models import ReadThread
from ..search.threads import threads_search
from ..threadevents.models import ThreadEvent
from .hooks import delete_post_hook, delete_thread_hook
from .models import Post, Thread


@transaction.atomic
def delete_thread(
    thread: Thread, update_search: bool = True, request: HttpRequest | None = None
):
    delete_thread_hook(_delete_thread_action, thread, update_search, request)


def _delete_thread_action(
    thread: Thread, update_search, request: HttpRequest | None = None
):
    category = thread.category

    if category.last_thread_id == thread.id:
        category.last_thread = None
        category.save(update_fields=["last_thread"])

    thread.first_post = None
    thread.last_post = None
    thread.solution = None
    thread.save(update_fields=["first_post", "last_post", "solution"])

    Attachment.objects.filter(thread=thread).update(
        category=None,
        thread=None,
        post=None,
        is_deleted=True,
    )

    ThreadEvent.objects.content_object(thread).clear_content_objects()

    if update_search:
        threads_search.delete_thread(thread)

    delete_all(PollVote, thread_id=thread.id)
    delete_all(Poll, thread_id=thread.id)

    delete_all(Like, thread_id=thread.id)
    delete_all(Notification, thread_id=thread.id)
    delete_all(PostEdit, thread_id=thread.id)
    delete_all(PrivateThreadMember, thread_id=thread.id)
    delete_all(ReadThread, thread_id=thread.id)
    delete_all(ThreadEvent, thread_id=thread.id)
    delete_all(WatchedThread, thread_id=thread.id)

    delete_all(Post, thread_id=thread.id)

    delete_one(thread)


@transaction.atomic
def delete_post(
    post: Post, update_search: bool = True, request: HttpRequest | None = None
):
    delete_post_hook(_delete_post_action, post, update_search, request)


def _delete_post_action(
    post: Post, update_search: bool = True, request: HttpRequest | None = None
):
    thread = post.thread

    Attachment.objects.filter(post=post).update(
        category=None,
        thread=None,
        post=None,
        is_deleted=True,
    )

    if update_search:
        threads_search.delete_post(post)

    delete_all(Like, post_id=post.id)
    delete_all(Notification, post_id=post.id)
    delete_all(PostEdit, post_id=post.id)

    save_thread_fields = set()
    if thread.first_post_id == post.id:
        thread.first_post = None
        save_thread_fields.add("first_post")
    if thread.last_post_id == post.id:
        thread.last_post = None
        save_thread_fields.add("last_post")
    if thread.solution_id == post.id:
        thread.solution = None
        save_thread_fields.add("solution")
    if save_thread_fields:
        thread.save(update_fields=save_thread_fields)

    delete_one(post)


def delete_user_threads(user, **kwargs):
    delete_users_attachments([user])

    recount_categories = set()
    recount_threads = set()

    Notification.objects.filter(
        Q(thread__starter=user) | Q(post__poster=user)
    ).delete()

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

