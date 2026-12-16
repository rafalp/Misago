from ...permissions.enums import CanHideOwnContent
from ...permissions.models import Moderator
from ..thread import (
    HideOwnThreadModerationAction,
    get_private_thread_moderation_actions,
    get_thread_moderation_actions,
)


def test_get_thread_moderation_actions_returns_actions_for_global_moderator(
    user_permissions_factory, moderator, thread
):
    user_permissions = user_permissions_factory(moderator)
    assert get_thread_moderation_actions(user_permissions, thread)


def test_get_thread_moderation_actions_returns_actions_for_category_moderator(
    user_permissions_factory, user, thread
):
    Moderator.objects.create(
        user=user,
        is_global=False,
        categories=[thread.category_id],
    )

    user_permissions = user_permissions_factory(user)
    assert get_thread_moderation_actions(user_permissions, thread)


def test_get_thread_moderation_actions_returns_empty_list_for_other_category_moderator(
    user_permissions_factory, user, thread, sibling_category
):
    Moderator.objects.create(
        user=user,
        is_global=False,
        categories=[sibling_category.id],
    )

    user_permissions = user_permissions_factory(user)
    assert not get_thread_moderation_actions(user_permissions, thread)


def test_get_thread_moderation_actions_returns_empty_list_for_user_without_own_content_permission(
    user_permissions_factory, user, user_thread
):
    user_permissions = user_permissions_factory(user)
    assert not get_thread_moderation_actions(user_permissions, user_thread)


def test_get_thread_moderation_actions_returns_actions_for_user_with_own_content_permission(
    user_permissions_factory, user, user_thread
):
    user.group.can_hide_own_threads = CanHideOwnContent.YES
    user.group.save()

    user_permissions = user_permissions_factory(user)
    assert get_thread_moderation_actions(user_permissions, user_thread) == [
        HideOwnThreadModerationAction
    ]


def test_get_thread_moderation_actions_returns_empty_list_for_user_with_own_content_permission(
    user_permissions_factory, user, thread
):
    user.group.can_hide_own_threads = CanHideOwnContent.YES
    user.group.save()

    user_permissions = user_permissions_factory(user)
    assert not get_thread_moderation_actions(user_permissions, thread)


def test_get_thread_moderation_actions_returns_empty_list_for_anonymous_user(
    user_permissions_factory, anonymous_user, thread
):
    user_permissions = user_permissions_factory(anonymous_user)
    assert not get_thread_moderation_actions(user_permissions, thread)


def test_get_private_thread_moderation_actions_returns_actions_for_global_moderator(
    user_permissions_factory, moderator, thread
):
    user_permissions = user_permissions_factory(moderator)
    assert get_private_thread_moderation_actions(user_permissions, thread)


def test_get_private_thread_moderation_actions_returns_actions_for_private_threads_moderator(
    user_permissions_factory, user, thread
):
    Moderator.objects.create(user=user, is_global=False, private_threads=True)

    user_permissions = user_permissions_factory(user)
    assert get_private_thread_moderation_actions(user_permissions, thread)


def test_get_private_thread_moderation_actions_returns_empty_list_for_category_moderator(
    user_permissions_factory, user, thread, sibling_category
):
    Moderator.objects.create(
        user=user,
        is_global=False,
        categories=[sibling_category.id],
    )

    user_permissions = user_permissions_factory(user)
    assert not get_private_thread_moderation_actions(user_permissions, thread)


def test_get_private_thread_moderation_actions_returns_empty_list_for_user_without_own_content_permission(
    user_permissions_factory, user, user_private_thread
):
    user_permissions = user_permissions_factory(user)
    assert not get_private_thread_moderation_actions(
        user_permissions, user_private_thread
    )


def test_get_private_thread_moderation_actions_returns_actions_for_user_with_own_content_permission(
    user_permissions_factory, user, user_private_thread
):
    user.group.can_hide_own_threads = CanHideOwnContent.YES
    user.group.save()

    user_permissions = user_permissions_factory(user)
    assert get_private_thread_moderation_actions(
        user_permissions, user_private_thread
    ) == [HideOwnThreadModerationAction]


def test_get_private_thread_moderation_actions_returns_empty_list_for_user_with_own_content_permission(
    user_permissions_factory, user, private_thread
):
    user.group.can_hide_own_threads = CanHideOwnContent.YES
    user.group.save()

    user_permissions = user_permissions_factory(user)
    assert not get_private_thread_moderation_actions(user_permissions, private_thread)


def test_get_private_thread_moderation_actions_returns_empty_list_for_anonymous_user(
    user_permissions_factory, anonymous_user, thread
):
    user_permissions = user_permissions_factory(anonymous_user)
    assert not get_private_thread_moderation_actions(user_permissions, thread)
