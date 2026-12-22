from html import escape
from typing import Iterable

from django.contrib.auth import get_user_model
from django.http import HttpRequest
from django.urls import reverse

from ..attachments.models import Attachment
from ..categories.models import Category
from ..likes.postfeed import get_post_feed_post_likes_data
from ..moderation.actions import PostModerationAction
from ..moderation.post import get_thread_post_moderation_actions
from ..moderation.views import get_moderation_action_choices
from ..permissions.check import permission_check
from ..permissions.postedits import (
    can_see_post_edit_count,
    check_see_post_edit_history_permission,
)
from ..permissions.proxy import UserPermissionsProxy
from ..permissions.solutions import (
    check_change_thread_solution_permission,
    check_clear_thread_solution_permission,
    check_lock_thread_solution_permission,
    check_select_thread_solution_permission,
    check_unlock_thread_solution_permission,
)
from ..permissions.threads import (
    check_edit_thread_post_permission,
    check_reply_thread_permission,
)
from ..solutions.validators import is_valid_thread_solution
from ..threadevents.models import ThreadEvent
from ..threadevents.types import thread_events_renderer
from .hooks import (
    populate_post_feed_data_hook,
)
from .models import Post, Thread
from .prefetch import prefetch_post_feed_data
from .statusmessages import (
    hidden_post_status_message,
    locked_post_status_message,
    solution_post_status_message,
    solved_post_status_message,
    unapproved_post_status_message,
)


class PostFeed:
    template_name: str = "misago/post_feed/index.html"
    htmx_like_template_name: str = "misago/post_feed/htmx_like.html"

    post_template_name: str = "misago/post_feed/post.html"
    hidden_post_template_name: str = "misago/post_feed/hidden_post.html"

    thread_event_template_name: str = "misago/post_feed/thread_event.html"

    request: HttpRequest
    user_permissions: UserPermissionsProxy

    category: Category
    thread: Thread
    thread: Thread
    posts: list[Post]
    events: list[ThreadEvent]

    animate_posts: set[int]
    animate_thread_events: set[int]

    unread_posts: set[int]
    selected_posts: set[int]

    allow_edit_thread: bool
    moderation: bool

    counter_start: int

    def __init__(
        self,
        request: HttpRequest,
        thread: Thread,
        posts: list[Post] | None = None,
        thread_events: list[ThreadEvent] | None = None,
    ):
        self.request = request
        self.user_permissions = request.user_permissions

        self.category = thread.category
        self.thread = thread
        self.posts = posts or []
        self.thread_events = thread_events or []

        self.animate_posts = set()
        self.animate_thread_events = set()

        self.unread_posts = set()
        self.selected_posts = set()

        self.allow_edit_thread = False
        self.moderation = False

        self.counter_start = 0

    def set_animated_posts(self, ids: Iterable[int]):
        self.animate_posts = set(ids)

    def set_animated_thread_events(self, ids: Iterable[int]):
        self.animate_thread_events = set(ids)

    def set_unread_posts(self, ids: Iterable[int]):
        self.unread_posts = set(ids)

    def set_selected_posts(self, ids: Iterable[int]):
        self.selected_posts = set(ids)

    def set_counter_start(self, counter_start: int):
        self.counter_start = counter_start

    def set_moderation(self, moderation: bool = False):
        self.moderation = moderation

    def set_allow_edit_thread(self, allow_edit_thread: bool):
        self.allow_edit_thread = allow_edit_thread

    def get_context_data(self, context: dict | None = None) -> dict:
        context_data = {
            "template_name": self.template_name,
            "items": self.get_feed_data(),
        }

        if context:
            context_data.update(context)

        return context_data

    def get_feed_data(self) -> list[dict]:
        feed: list[dict] = []

        for i, post in enumerate(self.posts):
            if post.category_id == self.category.id:
                post.category = self.category
            if post.thread_id == self.thread.id:
                post.thread = self.thread

            feed.append(self.get_post_data(post, i + self.counter_start + 1))

        for event in self.thread_events:
            if event.category_id == self.category.id:
                event.category = self.category
            if event.thread_id == self.thread.id:
                event.thread = self.thread

            feed.append(self.get_thread_event_data(event))

        feed.sort(key=lambda item: item["ordering"])

        previous_item = None
        for item in feed:
            item["previous_item"] = previous_item
            if item["type"] == "post":
                previous_item = f"post-{item['post'].id}"
            elif item["type"] == "thread_event":
                previous_item = f"event-{item['thread_event'].id}"

        prefetched_data = prefetch_post_feed_data(
            self.request.cache_versions,
            self.request.settings,
            self.request.user_permissions,
            self.posts,
            categories=[self.category],
            threads=[self.thread],
            thread_events=self.thread_events,
        )

        populate_post_feed_data_hook(
            self.populate_post_feed_data, feed, prefetched_data
        )

        return feed

    def get_post_data(self, post: Post, counter: int = 1) -> dict:
        if self.request.user.is_authenticated:
            poster_is_current_user = post.poster_id == self.request.user.id
        else:
            poster_is_current_user = False

        if post.is_hidden and not self.moderation:
            is_visible = False
            template_name = self.hidden_post_template_name
        else:
            is_visible = True
            template_name = self.post_template_name

        data = {
            "template_name": template_name,
            "type": "post",
            "post": post,
            "animate": post.id in self.animate_posts,
            "ordering": post.posted_at,
            "counter": counter,
            "poster": None,
            "poster_name": post.poster_name,
            "poster_group": None,
            "poster_is_current_user": poster_is_current_user,
            "poster_meta": None,
            "meta": None,
            "rich_text_data": None,
            "attachments": [],
            "status_messages_top": [],
            "status_messages_bottom": [],
            "edits": None,
            "updated_at": post.updated_at,
            "last_edit_reason": None,
            "edit_url": None,
            "quote_url": None,
            "select_solution_url": None,
            "clear_solution_url": None,
            "lock_solution_url": None,
            "unlock_solution_url": None,
            "moderation": self.moderation,
            "moderation_actions": [],
            "is_new": post.id in self.unread_posts,
            "is_solution": False,
            "is_hidden": post.is_hidden,
            "is_visible": is_visible,
            "is_selected": post.id in self.selected_posts,
            "post_body_top_components": [],
            "post_body_bottom_components": [],
        }

        if self.allow_reply_thread() and is_visible:
            data["quote_url"] = self.get_quote_post_url(post)

        if self.allow_edit_post(post) and is_visible:
            if post.id == self.thread.first_post_id and self.allow_edit_thread:
                data["edit_url"] = self.get_edit_thread_post_url()
            else:
                data["edit_url"] = self.get_edit_post_url(post)

        if post.edits and is_visible:
            if can_see_post_edit_count(
                self.user_permissions, self.category, self.thread, post
            ):
                data["edits"] = post.edits

            with permission_check():
                check_see_post_edit_history_permission(
                    self.user_permissions, self.category, self.thread, post
                )
                data["last_edited_at"] = post.updated_at
                data["show_last_editor"] = (
                    post.last_editor_id and post.last_editor_id != post.poster_id
                )
                data["last_editor_name"] = post.last_editor_name
                data["last_edit_reason"] = post.last_edit_reason
                data["edits_url"] = self.get_post_edits_url(post)

        return data

    def allow_reply_thread(self) -> bool:
        return False

    def get_quote_post_url(self, post: Post) -> str | None:
        return None

    def allow_edit_post(self, post: Post) -> bool:
        return False

    def get_edit_thread_post_url(self) -> str | None:
        return None

    def get_edit_post_url(self, post: Post) -> str | None:
        return None

    def get_post_edits_url(self, post: Post) -> str | None:
        return None

    def get_post_likes_url(self, post: Post) -> str | None:
        return None

    def get_post_like_url(self, post: Post) -> str | None:
        return None

    def get_post_unlike_url(self, post: Post) -> str | None:
        return None

    def get_thread_event_data(self, thread_event: ThreadEvent) -> dict:
        hide_url: str | None = None
        unhide_url: str | None = None
        delete_url: str | None = None

        if self.moderation:
            if thread_event.is_hidden:
                unhide_url = self.get_unhide_thread_event_url(thread_event)
            else:
                hide_url = self.get_hide_thread_event_url(thread_event)

            delete_url = self.get_delete_thread_event_url(thread_event)

        return {
            "template_name": self.thread_event_template_name,
            "animate": thread_event.id in self.animate_thread_events,
            "ordering": thread_event.created_at,
            "type": "thread_event",
            "thread_event": thread_event,
            "icon": "",
            "description": "",
            "actor": None,
            "actor_name": thread_event.actor_name,
            "actor_group": None,
            "context_object": None,
            "hide_url": hide_url,
            "unhide_url": unhide_url,
            "delete_url": delete_url,
            "moderation": self.moderation,
        }

    def get_hide_thread_event_url(self, thread_event: ThreadEvent) -> str | None:
        return None

    def get_unhide_thread_event_url(self, thread_event: ThreadEvent) -> str | None:
        return None

    def get_delete_thread_event_url(self, thread_event: ThreadEvent) -> str | None:
        return None

    def populate_post_feed_data(self, feed: list[dict], prefetched_data: dict) -> None:
        for item in feed:
            if item["type"] == "post":
                self.populate_post_data(item, item["post"], prefetched_data)
            if item["type"] == "thread_event":
                self.populate_thread_event_data(
                    item, item["thread_event"], prefetched_data
                )

    def populate_post_data(self, item: dict, post: Post, prefetched_data: dict) -> None:
        item["rich_text_data"] = prefetched_data

        post_meta = prefetched_data["posts_meta"].get(post.id)

        if post.poster_id:
            item["poster"] = post.poster = prefetched_data["users"].get(post.poster_id)

            if post.poster:
                item["poster_group"] = self.request.groups[post.poster.group_id]

            if user_status := prefetched_data["users_status"].get(post.poster_id):
                item["poster_status"] = user_status

            user_meta = prefetched_data["users_meta"].get(post.poster_id)
        else:
            user_meta = None

        if post_meta or user_meta:
            item["meta"] = {
                "id": "meta",
                "template_name": "misago/meta.html",
                "items": (user_meta or []) + (post_meta or []),
            }

        embedded_attachments = post.metadata.get("attachments", [])
        for attachment in prefetched_data["attachments"].values():
            if (
                attachment.post_id == post.id
                and attachment.id not in embedded_attachments
            ):
                item["attachments"].append(attachment)

        if item["attachments"]:
            item["attachments"].sort(reverse=True, key=lambda a: a.id)
            item["attachment_errors"] = prefetched_data["attachment_errors"]

        item["moderation_actions"] = get_moderation_action_choices(
            self.get_post_moderation_actions(post)
        )

        item["likes"] = get_post_feed_post_likes_data(
            self.request,
            post,
            post.id in prefetched_data["liked_posts"],
            self.get_post_likes_url(post),
            self.get_post_like_url(post),
            self.get_post_unlike_url(post),
        )

        if post.is_locked and (self.moderation or item["poster_is_current_user"]):
            item["status_messages_top"].append(locked_post_status_message(post))

        if post.is_hidden and self.moderation:
            item["status_messages_top"].append(hidden_post_status_message(post))

        if status_message := solved_post_status_message(post):
            item["status_messages_bottom"].append(status_message)

        if status_message := unapproved_post_status_message(
            post, item["poster_is_current_user"]
        ):
            item["status_messages_top"].append(status_message)

        item["is_solution"] = is_solution = post.id == self.thread.solution_id

        if not is_solution and is_valid_thread_solution(post, self.request):
            with permission_check():
                if self.thread.solution_id:
                    check_change_thread_solution_permission(self.user_permissions, post)
                else:
                    check_select_thread_solution_permission(self.user_permissions, post)

                item["select_solution_url"] = reverse(
                    "misago:thread-solution-select",
                    kwargs={
                        "thread_id": self.thread.id,
                        "slug": self.thread.slug,
                        "post_id": post.id,
                    },
                )

        elif is_solution:
            with permission_check():
                check_clear_thread_solution_permission(
                    self.user_permissions, self.thread
                )

                item["clear_solution_url"] = reverse(
                    "misago:thread-solution-clear",
                    kwargs={
                        "thread_id": self.thread.id,
                        "slug": self.thread.slug,
                    },
                )

            if self.thread.solution_is_locked:
                with permission_check():
                    check_unlock_thread_solution_permission(
                        self.user_permissions, self.thread
                    )

                    item["unlock_solution_url"] = reverse(
                        "misago:thread-solution-unlock",
                        kwargs={
                            "thread_id": self.thread.id,
                            "slug": self.thread.slug,
                        },
                    )

            else:
                with permission_check():
                    check_lock_thread_solution_permission(
                        self.user_permissions, self.thread
                    )

                    item["lock_solution_url"] = reverse(
                        "misago:thread-solution-lock",
                        kwargs={
                            "thread_id": self.thread.id,
                            "slug": self.thread.slug,
                        },
                    )

            solution_post_status_message_data = {
                "lock_url": item.get("lock_solution_url"),
                "unlock_url": item.get("unlock_solution_url"),
                "clear_url": item.get("clear_solution_url"),
            }
            item["status_messages_top"].append(
                solution_post_status_message(post, solution_post_status_message_data)
            )

    def get_post_moderation_actions(self, post: Post) -> list[PostModerationAction]:
        return []

    def populate_thread_event_data(
        self, item: dict, thread_event: ThreadEvent, prefetched_data: dict
    ) -> None:
        if thread_event.actor_id:
            item["actor"] = thread_event.actor = prefetched_data["users"].get(
                thread_event.actor_id
            )
            if thread_event.actor:
                item["actor_group"] = self.request.groups[thread_event.actor.group_id]

        if thread_event.content_type_id and thread_event.object_id:
            relation_name = None
            content_type_model = thread_event.content_type.model_class()
            if issubclass(content_type_model, Attachment):
                relation_name = "attachment"
            if issubclass(content_type_model, Category):
                relation_name = "categories"
            if issubclass(content_type_model, Thread):
                relation_name = "threads"
            if issubclass(content_type_model, Post):
                relation_name = "posts"
            if issubclass(content_type_model, get_user_model()):
                relation_name = "users"

            if relation_name:
                item["content_object"] = prefetched_data[relation_name].get(
                    thread_event.object_id
                )

        if thread_event_data := thread_events_renderer.render_thread_event(
            thread_event, prefetched_data
        ):
            item.update(thread_event_data)
        else:
            item.update(
                {"icon": "broken_image", "description": escape(thread_event.event_type)}
            )

    def get_like_context_data(self, post: Post, is_liked: bool) -> dict:
        return {
            "template_name": self.htmx_like_template_name,
            "post": post,
            "likes": get_post_feed_post_likes_data(
                self.request,
                post,
                is_liked,
                self.get_post_likes_url(post),
                self.get_post_like_url(post),
                self.get_post_unlike_url(post),
            ),
        }


class ThreadPostFeed(PostFeed):
    def allow_reply_thread(self) -> bool:
        if self.request.user.is_anonymous:
            return False

        with permission_check() as can_reply_thread:
            check_reply_thread_permission(
                self.request.user_permissions, self.thread.category, self.thread
            )

        return can_reply_thread

    def get_quote_post_url(self, post: Post) -> str:
        return (
            reverse(
                "misago:thread-reply",
                kwargs={"thread_id": self.thread.id, "slug": self.thread.slug},
            )
            + f"?quote={post.id}"
        )

    def allow_edit_post(self, post: Post) -> bool:
        if self.request.user.is_anonymous:
            return False

        with permission_check() as can_edit_post:
            check_edit_thread_post_permission(
                self.request.user_permissions, self.thread.category, self.thread, post
            )

        return can_edit_post

    def get_post_moderation_actions(self, post: Post) -> list[PostModerationAction]:
        return get_thread_post_moderation_actions(
            self.user_permissions, post, self.request
        )

    def get_edit_thread_post_url(self) -> str:
        return reverse(
            "misago:thread-edit",
            kwargs={"thread_id": self.thread.id, "slug": self.thread.slug},
        )

    def get_edit_post_url(self, post: Post) -> str | None:
        return reverse(
            "misago:thread-post-edit",
            kwargs={
                "thread_id": self.thread.id,
                "slug": self.thread.slug,
                "post_id": post.id,
            },
        )

    def get_post_edits_url(self, post: Post) -> str | None:
        return reverse(
            "misago:thread-post-edits",
            kwargs={
                "thread_id": self.thread.id,
                "slug": self.thread.slug,
                "post_id": post.id,
            },
        )

    def get_post_likes_url(self, post: Post) -> str | None:
        return reverse(
            "misago:thread-post-likes",
            kwargs={
                "thread_id": self.thread.id,
                "slug": self.thread.slug,
                "post_id": post.id,
            },
        )

    def get_post_like_url(self, post: Post) -> str | None:
        return reverse(
            "misago:thread-post-like",
            kwargs={
                "thread_id": self.thread.id,
                "slug": self.thread.slug,
                "post_id": post.id,
            },
        )

    def get_post_unlike_url(self, post: Post) -> str | None:
        return reverse(
            "misago:thread-post-unlike",
            kwargs={
                "thread_id": self.thread.id,
                "slug": self.thread.slug,
                "post_id": post.id,
            },
        )

    def get_hide_thread_event_url(self, thread_event: ThreadEvent) -> str | None:
        return reverse(
            "misago:thread-event-hide",
            kwargs={
                "thread_id": self.thread.id,
                "slug": self.thread.slug,
                "thread_event_id": thread_event.id,
            },
        )

    def get_unhide_thread_event_url(self, thread_event: ThreadEvent) -> str | None:
        return reverse(
            "misago:thread-event-unhide",
            kwargs={
                "thread_id": self.thread.id,
                "slug": self.thread.slug,
                "thread_event_id": thread_event.id,
            },
        )

    def get_delete_thread_event_url(self, thread_event: ThreadEvent) -> str | None:
        return reverse(
            "misago:thread-event-delete",
            kwargs={
                "thread_id": self.thread.id,
                "slug": self.thread.slug,
                "thread_event_id": thread_event.id,
            },
        )
