from django.contrib.auth import get_user_model

from ..attachments.models import Attachment
from ..categories.models import Category
from ..core.utils import slugify
from ..legal.models import Agreement
from ..likes.models import Like
from ..notifications.models import Notification
from ..polls.models import Poll, PollVote
from ..postedits.models import PostEdit
from ..threads.models import Post, Thread
from ..threadevents.models import ThreadEvent

User = get_user_model()


def change_username(user: User, new_name: str, changed_by: User | None = None):
    """Change a user's username and update denormalized references."""
    new_name = user.normalize_username(new_name)
    if new_name == user.username:
        return None

    old_name = user.username
    user.username = new_name
    user.slug = slugify(new_name)

    if user.pk:
        name_change = user.record_name_change(
            changed_by or user, new_name, old_name
        )
        update_username_references(user)

        from .signals import username_changed

        username_changed.send(sender=user)
        return name_change


def anonymize_username(user: User, new_name: str):
    """Set an anonymized username and update references without name history."""
    user.username = new_name
    user.slug = slugify(new_name)
    update_username_references(user)


def update_username_references(user: User):
    """Update denormalized username fields that reference ``user``."""
    Category.objects.filter(last_poster=user).update(
        last_poster_name=user.username, last_poster_slug=user.slug
    )

    Agreement.objects.filter(created_by=user).update(created_by_name=user.username)
    Agreement.objects.filter(last_modified_by=user).update(
        last_modified_by_name=user.username
    )

    Thread.objects.filter(starter=user).update(
        starter_name=user.username, starter_slug=user.slug
    )
    Thread.objects.filter(last_poster=user).update(
        last_poster_name=user.username, last_poster_slug=user.slug
    )
    Thread.objects.filter(solution_by=user).update(
        solution_by_name=user.username, solution_by_slug=user.slug
    )
    Thread.objects.filter(solution_selected_by=user).update(
        solution_selected_by_name=user.username,
        solution_selected_by_slug=user.slug,
    )

    ThreadEvent.objects.filter(actor=user).update(actor_name=user.username)
    ThreadEvent.objects.filter(hidden_by=user).update(hidden_by_name=user.username)
    ThreadEvent.objects.content_object(user).update(detail=user.username)

    Post.objects.filter(poster=user).update(poster_name=user.username)
    Post.objects.filter(last_editor=user).update(
        last_editor_name=user.username, last_editor_slug=user.slug
    )
    Post.objects.filter(hidden_by=user).update(
        hidden_by_name=user.username, hidden_by_slug=user.slug
    )
    PostEdit.objects.filter(user=user).update(
        user_name=user.username, user_slug=user.slug
    )
    PostEdit.objects.filter(hidden_by=user).update(
        hidden_by_name=user.username, hidden_by_slug=user.slug
    )

    Like.objects.filter(user=user).update(user_name=user.username, user_slug=user.slug)
    liked_posts = Post.objects.filter(
        id__in=Like.objects.filter(user=user).values("post_id")
    )
    for post in liked_posts.iterator(chunk_size=50):
        changed = False
        for like in post.last_likes:
            if like["id"] == user.id:
                like["username"] = user.username
                changed = True
        if changed:
            post.save(update_fields=["last_likes"])

    Attachment.objects.filter(user=user).update(
        user_name=user.username, user_slug=user.slug
    )
    Poll.objects.filter(starter=user).update(
        starter_name=user.username, starter_slug=user.slug
    )
    PollVote.objects.filter(voter=user).update(
        voter_name=user.username, voter_slug=user.slug
    )
    Notification.objects.filter(actor=user).update(actor_name=user.username)
