from ...permissions.enums import CanHideOwnContent
from ...permissions.models import Moderator
from ..post import (
    HidePostModerationAction,
    get_private_thread_post_moderation_actions,
    get_thread_post_moderation_actions,
)


def test_get_thread_post_moderation_actions_returns_actions_for_global_moderator(
    user_permissions_factory, moderator, post
):
    user_permissions = user_permissions_factory(moderator)
    assert get_thread_post_moderation_actions(user_permissions, post)


def test_get_thread_post_moderation_actions_returns_actions_for_category_moderator(
    user_permissions_factory, user, post
):
    Moderator.objects.create(
        user=user,
        is_global=False,
        categories=[post.category_id],
    )

    user_permissions = user_permissions_factory(user)
    assert get_thread_post_moderation_actions(user_permissions, post)


def test_get_thread_post_moderation_actions_returns_empty_list_for_other_category_moderator(
    user_permissions_factory, user, post, sibling_category
):
    Moderator.objects.create(
        user=user,
        is_global=False,
        categories=[sibling_category.id],
    )

    user_permissions = user_permissions_factory(user)
    assert not get_thread_post_moderation_actions(user_permissions, post)


def test_get_thread_post_moderation_actions_returns_empty_list_for_user_without_own_content_permission(
    user_permissions_factory, user, user_reply
):
    user_permissions = user_permissions_factory(user)
    assert not get_thread_post_moderation_actions(user_permissions, user_reply)


def test_get_thread_post_moderation_actions_returns_actions_for_user_with_own_content_permission(
    user_permissions_factory, user, user_reply
):
    user.group.can_hide_own_replies = CanHideOwnContent.YES
    user.group.save()

    user_permissions = user_permissions_factory(user)
    assert get_thread_post_moderation_actions(user_permissions, user_reply) == [
        HidePostModerationAction
    ]


def test_get_thread_post_moderation_actions_returns_empty_list_for_user_with_own_content_permission(
    user_permissions_factory, user, reply
):
    user.group.can_hide_own_replies = CanHideOwnContent.YES
    user.group.save()

    user_permissions = user_permissions_factory(user)
    assert not get_thread_post_moderation_actions(user_permissions, reply)


def test_get_thread_post_moderation_actions_returns_empty_list_for_anonymous_user(
    user_permissions_factory, anonymous_user, post
):
    user_permissions = user_permissions_factory(anonymous_user)
    assert not get_thread_post_moderation_actions(user_permissions, post)


def test_get_private_thread_post_moderation_actions_returns_actions_for_global_moderator(
    user_permissions_factory, moderator, post
):
    user_permissions = user_permissions_factory(moderator)
    assert get_private_thread_post_moderation_actions(user_permissions, post)


def test_get_private_thread_post_moderation_actions_returns_actions_for_private_threads_moderator(
    user_permissions_factory, user, post
):
    Moderator.objects.create(user=user, is_global=False, private_threads=True)

    user_permissions = user_permissions_factory(user)
    assert get_private_thread_post_moderation_actions(user_permissions, post)


def test_get_private_thread_post_moderation_actions_returns_empty_list_for_category_moderator(
    user_permissions_factory, user, post, sibling_category
):
    Moderator.objects.create(
        user=user,
        is_global=False,
        categories=[sibling_category.id],
    )

    user_permissions = user_permissions_factory(user)
    assert not get_private_thread_post_moderation_actions(user_permissions, post)


def test_get_private_thread_post_moderation_actions_returns_empty_list_for_user_without_own_content_permission(
    user_permissions_factory, user, user_reply
):
    user_permissions = user_permissions_factory(user)
    assert not get_private_thread_post_moderation_actions(user_permissions, user_reply)


def test_get_private_thread_post_moderation_actions_returns_actions_for_user_with_own_content_permission(
    user_permissions_factory, user, user_reply
):
    user.group.can_hide_own_replies = CanHideOwnContent.YES
    user.group.save()

    user_permissions = user_permissions_factory(user)
    assert get_private_thread_post_moderation_actions(user_permissions, user_reply) == [
        HidePostModerationAction
    ]


def test_get_private_thread_post_moderation_actions_returns_empty_list_for_user_with_own_content_permission(
    user_permissions_factory, user, reply
):
    user.group.can_hide_own_replies = CanHideOwnContent.YES
    user.group.save()

    user_permissions = user_permissions_factory(user)
    assert not get_private_thread_post_moderation_actions(user_permissions, reply)


def test_get_private_thread_post_moderation_actions_returns_empty_list_for_anonymous_user(
    user_permissions_factory, anonymous_user, post
):
    user_permissions = user_permissions_factory(anonymous_user)
    assert not get_private_thread_post_moderation_actions(user_permissions, post)
