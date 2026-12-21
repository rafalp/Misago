from typing import TYPE_CHECKING, Iterable, Protocol

from django.conf import settings as dj_settings
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.utils.translation import npgettext, pgettext

from ..attachments.models import Attachment
from ..categories.enums import CategoryTree
from ..categories.models import Category
from ..conf.dynamicsettings import DynamicSettings
from ..formats.dates import age_short, date_format
from ..formats.numbers import format_number
from ..likes.models import Like
from ..metadata import TextMetadata
from ..permissions.attachments import check_download_attachment_permission
from ..permissions.check import permission_check
from ..permissions.generic import (
    check_access_category_permission,
    check_access_post_permission,
    check_access_thread_permission,
)
from ..permissions.proxy import UserPermissionsProxy
from ..privatethreads.members import prefetch_private_thread_member_ids
from ..threadevents.models import ThreadEvent
from ..users.models import Group
from ..userstatus.enums import ShowUserStatus
from ..userstatus.status import get_user_statuses
from .hooks import create_prefetch_post_feed_data_pipeline_hook
from .models import Post, Thread

if TYPE_CHECKING:
    from ..users.models import User


__all__ = [
    "PrefetchPostFeedDataOperation",
    "PrefetchPostFeedDataPipeline",
    "prefetch_post_feed_data",
]


def prefetch_post_feed_data(
    cache_versions: dict[str, str],
    settings: DynamicSettings,
    permissions: UserPermissionsProxy,
    posts: Iterable[Post],
    *,
    categories: Iterable[Category] | None = None,
    threads: Iterable[Thread] | None = None,
    thread_events: Iterable[ThreadEvent] | None = None,
    attachments: Iterable[Attachment] | None = None,
    users: Iterable["User"] | None = None,
) -> dict:
    prefetch_pipeline = create_prefetch_post_feed_data_pipeline_hook(
        _create_prefetch_post_feed_data_pipeline_action,
        cache_versions,
        settings,
        permissions,
        posts,
        categories=categories,
        threads=threads,
        thread_events=thread_events,
        attachments=attachments,
        users=users,
    )
    return prefetch_pipeline()


def _create_prefetch_post_feed_data_pipeline_action(
    cache_versions: dict[str, str],
    settings: DynamicSettings,
    permissions: UserPermissionsProxy,
    posts: Iterable[Post],
    *,
    categories: Iterable[Category] | None = None,
    threads: Iterable[Thread] | None = None,
    thread_events: Iterable[ThreadEvent] | None = None,
    attachments: Iterable[Attachment] | None = None,
    users: Iterable["User"] | None = None,
) -> "PrefetchPostFeedDataPipeline":
    pipeline = PrefetchPostFeedDataPipeline(
        cache_versions,
        settings,
        permissions,
        categories=categories,
        threads=threads,
        posts=posts,
        thread_events=thread_events,
        attachments=attachments,
        users=users,
    )

    pipeline.add(find_attachment_ids)
    pipeline.add(fetch_attachments)
    pipeline.add(find_post_ids)
    pipeline.add(fetch_likes)
    pipeline.add(fetch_posts)
    pipeline.add(find_thread_ids)
    pipeline.add(fetch_threads)
    pipeline.add(find_category_ids)
    pipeline.add(fetch_categories)
    pipeline.add(fetch_private_threads_members)
    pipeline.add(find_users_ids)
    pipeline.add(fetch_users)
    pipeline.add(fetch_users_groups)
    pipeline.add(fetch_users_statuses)
    pipeline.add(fetch_users_meta)
    pipeline.add(check_categories_permissions)
    pipeline.add(check_threads_permissions)
    pipeline.add(check_posts_permissions)
    pipeline.add(check_attachments_permissions)

    return pipeline


class PrefetchPostFeedDataOperation(Protocol):
    def __call__(
        self,
        data: dict,
        settings: DynamicSettings,
        permissions: UserPermissionsProxy,
    ) -> None:
        pass


class PrefetchPostFeedDataPipeline:
    operations: list[PrefetchPostFeedDataOperation]

    cache_versions: dict[str, str]
    settings: DynamicSettings
    permissions: UserPermissionsProxy

    categories: list[Category]
    threads: list[Thread]
    posts: list[Post]
    thread_events: list[ThreadEvent]
    attachments: list[Attachment]
    users: list["User"]
    extra_kwargs: dict

    def __init__(
        self,
        cache_versions: dict[str, str],
        settings: DynamicSettings,
        permissions: UserPermissionsProxy,
        *,
        posts: Iterable[Post],
        categories: Iterable[Category] | None = None,
        threads: Iterable[Thread] | None = None,
        thread_events: Iterable[ThreadEvent] | None = None,
        attachments: Iterable[Attachment] | None = None,
        users: Iterable["User"] | None = None,
        **kwargs,
    ):
        self.operations = []

        self.cache_versions = cache_versions
        self.settings = settings
        self.permissions = permissions

        self.categories = categories or []
        self.threads = threads or []
        self.posts = list(posts)
        self.thread_events = thread_events or []
        self.attachments = attachments or []
        self.users = list(users) if users else []

        if permissions.user.is_authenticated and permissions.user not in self.users:
            self.users.append(permissions.user)

        self.extra_kwargs = kwargs

    def __call__(self) -> dict:
        data = {
            "category_ids": set(),
            "thread_ids": set(),
            "post_ids": set(),
            "attachment_ids": set(),
            "user_ids": set(),
            "poster_ids": set(p.poster_id for p in self.posts if p.poster_id),
            "categories": {c.id: c for c in self.categories if c.id},
            "visible_categories": {c.id for c in self.categories if c.id},
            "threads": {t.id: t for t in self.threads if t.id},
            "visible_threads": {t.id for t in self.threads if t.id},
            "posts": {p.id: p for p in self.posts if p.id},
            "posts_meta": {},
            "visible_posts": {p.id for p in self.posts if p.id},
            "liked_posts": set(),
            "thread_events": {u.id: u for u in self.thread_events},
            "visible_thread_events": {u for u in self.thread_events},
            "attachments": {a.id: a for a in self.attachments},
            "attachment_errors": {},
            "users": {u.id: u for u in self.users},
            "users_status": {},
            "users_meta": {},
            "extra_kwargs": self.extra_kwargs,
            "metadata": {},
        }

        if self.posts and not self.posts[0].id:
            data["metadata"] = self.posts[0].metadata

        for op in self.operations:
            op(data, self)

        return data

    def __contains__(self, op: PrefetchPostFeedDataOperation) -> bool:
        return op in self.operations

    def add(self, op: PrefetchPostFeedDataOperation):
        self.operations.append(op)

    def add_before(
        self,
        op: PrefetchPostFeedDataOperation,
        before: PrefetchPostFeedDataOperation,
    ):
        success = False
        new_operations: list[PrefetchPostFeedDataOperation] = []

        for existing_step in self.operations:
            if existing_step == before:
                new_operations.append(op)
                success = True
            new_operations.append(existing_step)

        self.operations = new_operations

        if not success:
            raise ValueError(
                f"Operation '{before}' doesn't exist in this loader instance"
            )

    def add_after(
        self,
        op: PrefetchPostFeedDataOperation,
        after: PrefetchPostFeedDataOperation,
    ):
        success = False
        new_operations: list[PrefetchPostFeedDataOperation] = []

        for existing_step in self.operations:
            new_operations.append(existing_step)
            if existing_step == after:
                new_operations.append(op)
                success = True

        self.operations = new_operations

        if not success:
            raise ValueError(
                f"Operation '{after}' doesn't exist in this loader instance"
            )


def find_category_ids(
    data: dict,
    pipeline: PrefetchPostFeedDataPipeline,
):
    for post in data["posts"].values():
        if post.category_id:
            data["category_ids"].add(post.category_id)

    for thread in data["threads"].values():
        if thread.category_id:
            data["category_ids"].add(thread.category_id)

    for thread_event in data["thread_events"].values():
        if object_id := thread_event.get_object_id_for_type(Category):
            data["category_ids"].add(object_id)

    for attachment in data["attachments"].values():
        if attachment.category_id:
            data["category_ids"].add(attachment.category_id)


def fetch_categories(
    data: dict,
    pipeline: PrefetchPostFeedDataPipeline,
):
    if ids_to_fetch := data["category_ids"].difference(data["categories"]):
        queryset = Category.objects.filter(id__in=ids_to_fetch)
        data["categories"].update({c.id: c for c in queryset})


def find_thread_ids(
    data: dict,
    pipeline: PrefetchPostFeedDataPipeline,
):
    for post in data["posts"].values():
        if post.thread_id:
            data["thread_ids"].add(post.thread_id)

    for thread_event in data["thread_events"].values():
        if object_id := thread_event.get_object_id_for_type(Thread):
            data["thread_ids"].add(object_id)

    for attachment in data["attachments"].values():
        if attachment.thread_id:
            data["thread_ids"].add(attachment.thread_id)


def fetch_threads(
    data: dict,
    pipeline: PrefetchPostFeedDataPipeline,
):
    if ids_to_fetch := data["thread_ids"].difference(data["threads"]):
        queryset = Thread.objects.filter(id__in=ids_to_fetch)
        data["threads"].update({t.id: t for t in queryset})


def fetch_private_threads_members(
    data: dict,
    pipeline: PrefetchPostFeedDataPipeline,
):
    private_threads: list[Thread] = []
    for thread in data["threads"].values():
        category = data["categories"][thread.category_id]
        if category.tree_id == CategoryTree.PRIVATE_THREADS:
            private_threads.append(thread)

    if private_threads:
        prefetch_private_thread_member_ids(private_threads)


def find_post_ids(
    data: dict,
    pipeline: PrefetchPostFeedDataPipeline,
):
    for thread_event in data["thread_events"].values():
        if object_id := thread_event.get_object_id_for_type(Post):
            data["post_ids"].add(object_id)

    for attachment in data["attachments"].values():
        if attachment.post_id:
            data["post_ids"].add(attachment.post_id)

    quoted_posts: set[int] = set()
    for post in data["posts"].values():
        if related_posts := post.metadata.get("posts"):
            quoted_posts.update(related_posts)

    if extra_posts := data["metadata"].get("posts"):
        quoted_posts.update(extra_posts)

    if quoted_posts := sorted(quoted_posts, reverse=True)[
        : dj_settings.MISAGO_QUOTED_POSTS_LIMIT
    ]:
        data["post_ids"].update(quoted_posts)


def fetch_posts(
    data: dict,
    pipeline: PrefetchPostFeedDataPipeline,
):
    if ids_to_fetch := data["post_ids"].difference(data["posts"]):
        queryset = Post.objects.filter(id__in=ids_to_fetch)
        data["posts"].update({p.id: p for p in queryset})


def find_attachment_ids(
    data: dict,
    pipeline: PrefetchPostFeedDataPipeline,
):
    for post in data["posts"].values():
        data["attachment_ids"].update(post.metadata.get("attachments", []))

    for thread_event in data["thread_events"].values():
        if object_id := thread_event.get_object_id_for_type(Attachment):
            data["attachment_ids"].add(object_id)

    if extra_attachments := data["metadata"].get("attachments"):
        data["attachment_ids"].update(extra_attachments)


def fetch_attachments(
    data: dict,
    pipeline: PrefetchPostFeedDataPipeline,
):
    queryset = Attachment.objects.filter(post_id__in=data["posts"])

    embedded_attachments = data["attachment_ids"].difference(data["attachments"])
    if pipeline.settings.additional_embedded_attachments_limit and embedded_attachments:
        queryset = queryset.union(
            Attachment.objects.filter(id__in=embedded_attachments, post__isnull=False)
            .exclude(post_id__in=data["posts"])
            .order_by("-id")[: pipeline.settings.additional_embedded_attachments_limit]
        )

    data["attachments"].update({a.id: a for a in queryset})


def fetch_likes(
    data: dict,
    pipeline: PrefetchPostFeedDataPipeline,
):
    if not pipeline.permissions.user.is_authenticated:
        return

    user_id = pipeline.permissions.user.id

    fetch_posts: set[int] = set()
    for post in data["posts"].values():
        # Fast look-up user in post's last likes
        if post.last_likes:
            users_ids = [like["id"] for like in post.last_likes if like["id"]]
            if user_id in users_ids:
                data["liked_posts"].add(post.id)

        # Fallback to fetch like from the database if we can't rely on last likes miss
        if (
            post.id not in data["liked_posts"]
            and post.last_likes
            and post.likes > len(post.last_likes)
        ):
            fetch_posts.add(post.id)

    if fetch_posts:
        data["liked_posts"].update(
            Like.objects.filter(user_id=user_id, post_id__in=fetch_posts).values_list(
                "post_id", flat=True
            )
        )


def check_categories_permissions(
    data: dict,
    pipeline: PrefetchPostFeedDataPipeline,
):
    for category in tuple(data["categories"].values()):
        if category.id in data["visible_categories"]:
            continue  # Skip previously checked categories

        try:
            check_access_category_permission(pipeline.permissions, category)
        except (Http404, PermissionDenied):
            data["categories"].pop(category.id)

    data.pop("visible_categories")


def check_threads_permissions(
    data: dict,
    pipeline: PrefetchPostFeedDataPipeline,
):
    for thread in tuple(data["threads"].values()):
        if thread.id in data["visible_threads"]:
            continue  # Skip previously checked threads

        try:
            if thread.category_id not in data["categories"]:
                raise Http404()

            check_access_thread_permission(
                pipeline.permissions,
                data["categories"][thread.category_id],
                thread,
            )
        except (Http404, PermissionDenied):
            data["threads"].pop(thread.id)

    data.pop("visible_threads")


def check_posts_permissions(
    data: dict,
    pipeline: PrefetchPostFeedDataPipeline,
):
    for post in tuple(data["posts"].values()):
        if post.id in data["visible_posts"]:
            continue  # Skip previously checked posts

        try:
            if post.category_id not in data["categories"]:
                raise Http404()
            if post.thread_id not in data["threads"]:
                raise Http404()

            check_access_post_permission(
                pipeline.permissions,
                data["categories"][post.category_id],
                data["threads"][post.thread_id],
                post,
            )
        except (Http404, PermissionDenied):
            data["posts"].pop(post.id)

    data.pop("visible_posts")


def check_attachments_permissions(
    data: dict,
    pipeline: PrefetchPostFeedDataPipeline,
):
    attachments_list = sorted(
        data["attachments"].values(), reverse=True, key=lambda a: a.id
    )

    attachments: dict[int, Attachment] = {}
    for attachment in attachments_list:
        try:
            if attachment.category_id:
                attachment.category = data["categories"][attachment.category_id]
            if attachment.thread_id:
                attachment.thread = data["threads"][attachment.thread_id]
            if attachment.post_id:
                attachment.post = data["posts"][attachment.post_id]
        except KeyError:
            continue

        with permission_check() as can_download:
            check_download_attachment_permission(
                pipeline.permissions,
                attachment.category,
                attachment.thread,
                attachment.post,
                attachment,
            )

        if can_download or not can_download.not_found:
            attachments[attachment.id] = attachment

        if can_download.permission_denied:
            data["attachment_errors"][attachment.id] = can_download

    data["attachments"] = attachments


def find_users_ids(
    data: dict,
    pipeline: PrefetchPostFeedDataPipeline,
):
    for post in data["posts"].values():
        data["user_ids"].add(post.poster_id)

    for thread_event in data["thread_events"].values():
        if thread_event.actor_id:
            data["user_ids"].add(thread_event.actor_id)
        if object_id := thread_event.get_object_id_for_type(get_user_model()):
            data["user_ids"].add(object_id)


def fetch_users(
    data: dict,
    pipeline: PrefetchPostFeedDataPipeline,
):
    if ids_to_fetch := data["user_ids"].difference(data["users"]):
        queryset = get_user_model().objects.filter(id__in=ids_to_fetch, is_active=True)
        data["users"].update({u.id: u for u in queryset})


def fetch_users_groups(
    data: dict,
    pipeline: PrefetchPostFeedDataPipeline,
):
    # TODO: use `request.groups` proxy instead
    users = data["users"].values()

    ids_to_fetch: set[int] = set(u.group_id for u in users)
    if ids_to_fetch:
        groups = {g.id: g for g in Group.objects.filter(id__in=ids_to_fetch)}
        for user in users:
            user.group = groups[user.group_id]


def fetch_users_statuses(
    data: dict,
    pipeline: PrefetchPostFeedDataPipeline,
):
    if pipeline.permissions.user.is_authenticated:
        show_status = pipeline.settings.posts_show_user_status_authenticated
    else:
        show_status = pipeline.settings.posts_show_user_status_anonymous

    if show_status == ShowUserStatus.NONE:
        return

    data["users_status"] = get_user_statuses(
        [data["users"][poster_id] for poster_id in data["poster_ids"]],
        pipeline.cache_versions,
        pipeline.settings,
        pipeline.permissions,
        bans_only=show_status == ShowUserStatus.BANS,
    )


def fetch_users_meta(
    data: dict,
    pipeline: PrefetchPostFeedDataPipeline,
):
    for user_id, user in data["users"].items():
        if user_id not in data["poster_ids"]:
            continue

        data["users_meta"][user_id] = meta = []

        if user.posts:
            tooltip = npgettext(
                "user meta posts", "%(posts)s post", "%(posts)s posts", user.posts
            ) % {"posts": format_number(user.posts)}

            meta.append(
                TextMetadata(
                    id="user-posts",
                    text=format_number(user.posts, abbr_thousands=True),
                    icon="tabler/messages.svg",
                    tooltip=tooltip,
                    aria_label=tooltip,
                )
            )

        tooltip_tpl = pgettext("user meta age", "Joined on %(timestamp)s")
        tooltip = tooltip_tpl % {"timestamp": date_format(user.joined_on)}

        meta.append(
            TextMetadata(
                id="user-age",
                text=age_short(user.joined_on),
                icon="tabler/calendar-event-filled.svg",
                tooltip=tooltip,
                aria_label=tooltip,
                attrs={
                    "mg-attr": "title, aria-label",
                    "mg-attr-value": tooltip_tpl,
                    "mg-attr-replace": (
                        f"timestamp:fulldatetime={user.joined_on.isoformat()}"
                    ),
                },
            )
        )
