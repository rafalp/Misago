import pytest
from django.urls import reverse

from ...conf.test import override_dynamic_settings
from ...permissions.enums import CategoryPermission
from ...permissions.models import Moderator
from ...polls.models import Poll
from ...search.models import PostSearch, ThreadSearch
from ...search.threads import threads_search
from ...solutions.select import select_thread_solution
from ...test import UNORDERED, assert_contains, assert_not_contains
from ...testutils import grant_category_group_permissions
from ...threadevents.enums import ThreadEventTypeName
from ...threadevents.models import ThreadEvent
from ..enums import ThreadPinned
from ..models import Thread


@pytest.fixture
def mock_synchronize_categories(mocker):
    return mocker.patch("misago.moderation.threads.synchronize_categories")


@pytest.fixture
def mock_delete_duplicate_watched_threads(mocker):
    return mocker.patch("misago.moderation.threads.delete_duplicate_watched_threads")


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_pin_everywhere_threads_moderation_action_pins_unpinned_threads(
    thread_factory, moderator_client, default_category
):
    thread = thread_factory(default_category)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "pin_everywhere", "threads": [thread.id]},
    )
    assert response.status_code == 302
    assert response["location"] == reverse("misago:thread-list")

    thread.refresh_from_db()
    assert thread.pinned == ThreadPinned.EVERYWHERE
    assert thread.has_events

    ThreadEvent.objects.get(
        thread=thread,
        event_type=ThreadEventTypeName.PINNED_EVERYWHERE,
    )


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_pin_everywhere_threads_moderation_action_pins_pinned_category_threads(
    thread_factory, moderator_client, default_category
):
    thread = thread_factory(default_category, pinned=ThreadPinned.CATEGORY)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "pin_everywhere", "threads": [thread.id]},
    )
    assert response.status_code == 302
    assert response["location"] == reverse("misago:thread-list")

    thread.refresh_from_db()
    assert thread.pinned == ThreadPinned.EVERYWHERE
    assert thread.has_events

    ThreadEvent.objects.get(
        thread=thread,
        event_type=ThreadEventTypeName.PINNED_EVERYWHERE,
    )


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_pin_everywhere_threads_moderation_action_validates_threads(
    thread_factory, moderator_client, default_category
):
    thread = thread_factory(default_category, pinned=ThreadPinned.EVERYWHERE)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "pin_everywhere", "threads": [thread.id]},
    )
    assert_contains(response, "Threads are already pinned.")

    assert not ThreadEvent.objects.exists()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_pin_category_threads_moderation_action_pins_unpinned_threads(
    thread_factory, moderator_client, default_category
):
    thread = thread_factory(default_category)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "pin_category", "threads": [thread.id]},
    )
    assert response.status_code == 302
    assert response["location"] == reverse("misago:thread-list")

    thread.refresh_from_db()
    assert thread.pinned == ThreadPinned.CATEGORY
    assert thread.has_events

    ThreadEvent.objects.get(
        thread=thread,
        event_type=ThreadEventTypeName.PINNED_CATEGORY,
    )


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_pin_category_threads_moderation_action_pins_pinned_everywhere_threads(
    thread_factory, moderator_client, default_category
):
    thread = thread_factory(default_category, pinned=ThreadPinned.EVERYWHERE)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "pin_category", "threads": [thread.id]},
    )
    assert response.status_code == 302
    assert response["location"] == reverse("misago:thread-list")

    thread.refresh_from_db()
    assert thread.pinned == ThreadPinned.CATEGORY
    assert thread.has_events

    ThreadEvent.objects.get(
        thread=thread,
        event_type=ThreadEventTypeName.PINNED_CATEGORY,
    )


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_pin_category_threads_moderation_action_validates_threads(
    thread_factory, moderator_client, default_category
):
    thread = thread_factory(default_category, pinned=ThreadPinned.CATEGORY)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "pin_category", "threads": [thread.id]},
    )
    assert_contains(response, "Threads are already pinned.")

    assert not ThreadEvent.objects.exists()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_unpin_threads_moderation_action_unpins_pinned_everywhere_threads(
    thread_factory, moderator_client, default_category
):
    thread = thread_factory(default_category, pinned=ThreadPinned.EVERYWHERE)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "unpin", "threads": [thread.id]},
    )
    assert response.status_code == 302
    assert response["location"] == reverse("misago:thread-list")

    thread.refresh_from_db()
    assert thread.pinned == ThreadPinned.NONE
    assert thread.has_events

    ThreadEvent.objects.get(
        thread=thread,
        event_type=ThreadEventTypeName.UNPINNED,
    )


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_unpin_threads_moderation_action_unpins_pinned_category_threads(
    thread_factory, moderator_client, default_category
):
    thread = thread_factory(default_category, pinned=ThreadPinned.CATEGORY)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "unpin", "threads": [thread.id]},
    )
    assert response.status_code == 302
    assert response["location"] == reverse("misago:thread-list")

    thread.refresh_from_db()
    assert thread.pinned == ThreadPinned.NONE
    assert thread.has_events

    ThreadEvent.objects.get(
        thread=thread,
        event_type=ThreadEventTypeName.UNPINNED,
    )


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_unpin_moderation_action_validates_threads(
    thread_factory, moderator_client, default_category
):
    thread = thread_factory(default_category)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "unpin", "threads": [thread.id]},
    )
    assert_contains(response, "Threads are already unpinned.")

    assert not ThreadEvent.objects.exists()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_lock_moderation_action_locks_threads(
    thread_factory, moderator, moderator_client, default_category
):
    thread = thread_factory(default_category)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "lock", "threads": [thread.id]},
    )
    assert_contains(response, "Lock threads")
    assert_contains(response, "Reason for lock")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {
            "moderation": "lock",
            "threads": [thread.id],
            "moderation-lock_reason": "Lorem ipsum",
            "confirm": True,
        },
    )
    assert response.status_code == 302

    thread.refresh_from_db()
    assert thread.is_locked
    assert thread.locked_at
    assert thread.locked_by == moderator
    assert thread.locked_by_name == moderator.username
    assert thread.locked_by_slug == moderator.slug
    assert thread.lock_reason == "Lorem ipsum"
    assert thread.has_events

    ThreadEvent.objects.get(
        thread=thread,
        event_type=ThreadEventTypeName.LOCKED,
    )


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_lock_moderation_action_validates_threads(
    thread_factory, moderator_client, default_category
):
    thread = thread_factory(default_category, is_locked=True)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "lock", "threads": [thread.id]},
    )
    assert_contains(response, "Threads are already locked.")

    assert not ThreadEvent.objects.exists()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_unlock_moderation_action_unlocks_threads(
    thread_factory, moderator_client, default_category
):
    thread = thread_factory(default_category, is_locked=True)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "unlock", "threads": [thread.id]},
    )
    assert response.status_code == 302
    assert response["location"] == reverse("misago:thread-list")

    thread.refresh_from_db()
    assert not thread.is_locked
    assert thread.has_events

    ThreadEvent.objects.get(
        thread=thread,
        event_type=ThreadEventTypeName.UNLOCKED,
    )


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_unlock_moderation_action_validates_threads(
    thread_factory, moderator_client, default_category
):
    thread = thread_factory(default_category)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "unlock", "threads": [thread.id]},
    )
    assert_contains(response, "Threads are already unlocked.")

    assert not ThreadEvent.objects.exists()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_hide_moderation_action_hides_threads(
    mocker,
    thread_factory,
    moderator_client,
    moderator,
    default_category,
    mock_synchronize_categories,
):
    mock_threads_search = mocker.patch(
        "misago.moderation.threads.threads_search", autospec=True
    )

    thread = thread_factory(default_category)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "hide", "threads": [thread.id]},
    )
    assert_contains(response, "Hide threads")
    assert_contains(response, "Reason for hiding")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {
            "moderation": "hide",
            "threads": [thread.id],
            "moderation-hide_reason": "Lorem ipsum",
            "confirm": True,
        },
    )
    assert response.status_code == 302
    assert response["location"] == reverse("misago:thread-list")

    thread.refresh_from_db()
    assert thread.is_hidden
    assert thread.hidden_at
    assert thread.hidden_by == moderator
    assert thread.hidden_by_name == moderator.username
    assert thread.hidden_by_slug == moderator.slug
    assert thread.hide_reason == "Lorem ipsum"
    assert thread.has_events

    ThreadEvent.objects.get(
        thread=thread,
        event_type=ThreadEventTypeName.HIDDEN,
    )

    mock_threads_search.bulk_update_threads.assert_called_once_with(
        {"is_hidden": True}, threads=[thread]
    )
    mock_threads_search.bulk_update_posts.assert_called_once_with(
        {"thread_is_hidden": True}, threads=[thread]
    )

    mock_synchronize_categories.delay.assert_called_once_with([default_category.id])


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_hide_moderation_action_validates_threads(
    thread_factory, moderator_client, default_category, mock_synchronize_categories
):
    thread = thread_factory(default_category, is_hidden=True)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "hide", "threads": [thread.id]},
    )
    assert_contains(response, "Threads are already hidden.")

    assert not ThreadEvent.objects.exists()

    mock_synchronize_categories.delay.assert_not_called()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_unhide_moderation_action_unhides_threads(
    mocker,
    thread_factory,
    moderator_client,
    default_category,
    mock_synchronize_categories,
):
    mock_threads_search = mocker.patch(
        "misago.moderation.threads.threads_search", autospec=True
    )

    thread = thread_factory(default_category, is_hidden=True)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "unhide", "threads": [thread.id]},
    )
    assert response.status_code == 302
    assert response["location"] == reverse("misago:thread-list")

    thread.refresh_from_db()
    assert not thread.is_hidden
    assert thread.hidden_at is None
    assert thread.hidden_by is None
    assert thread.hidden_by_name is None
    assert thread.hidden_by_slug is None
    assert thread.hide_reason is None
    assert thread.has_events

    ThreadEvent.objects.get(
        thread=thread,
        event_type=ThreadEventTypeName.UNHIDDEN,
    )

    mock_threads_search.bulk_update_threads.assert_called_once_with(
        {"is_hidden": False}, threads=[thread]
    )
    mock_threads_search.bulk_update_posts.assert_called_once_with(
        {"thread_is_hidden": False}, threads=[thread]
    )

    mock_synchronize_categories.delay.assert_called_once_with([default_category.id])


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_unhide_moderation_action_validates_threads(
    thread_factory, moderator_client, default_category, mock_synchronize_categories
):
    thread = thread_factory(default_category)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "unhide", "threads": [thread.id]},
    )
    assert_contains(response, "Threads are already unhidden.")

    assert not ThreadEvent.objects.exists()

    mock_synchronize_categories.delay.assert_not_called()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_approve_moderation_action_approves_threads(
    mocker,
    thread_factory,
    moderator_client,
    default_category,
    mock_synchronize_categories,
):
    mock_threads_search = mocker.patch(
        "misago.moderation.threads.threads_search", autospec=True
    )

    thread = thread_factory(default_category, is_unapproved=True)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "approve", "threads": [thread.id]},
    )
    assert response.status_code == 302
    assert response["location"] == reverse("misago:thread-list")

    thread.refresh_from_db()
    assert not thread.is_unapproved
    assert thread.has_events

    ThreadEvent.objects.get(
        thread=thread,
        event_type=ThreadEventTypeName.APPROVED,
    )

    mock_threads_search.bulk_update_threads({"is_unapproved": False}, threads=[thread])
    mock_threads_search.bulk_update_posts(
        {"thread_is_unapproved": False}, threads=[thread]
    )

    mock_synchronize_categories.delay.assert_called_once_with([default_category.id])


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_approve_moderation_action_validates_threads(
    thread_factory, moderator_client, default_category, mock_synchronize_categories
):
    thread = thread_factory(default_category)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "approve", "threads": [thread.id]},
    )
    assert_contains(response, "Threads are already approved.")

    assert not ThreadEvent.objects.exists()

    mock_synchronize_categories.delay.assert_not_called()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_require_reply_approval_moderation_action_requires_threads_reply_approval(
    thread_factory, moderator_client, default_category
):
    thread = thread_factory(default_category)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "require_reply_approval", "threads": [thread.id]},
    )
    assert response.status_code == 302
    assert response["location"] == reverse("misago:thread-list")

    thread.refresh_from_db()
    assert thread.require_reply_approval
    assert thread.has_events

    ThreadEvent.objects.get(
        thread=thread,
        event_type=ThreadEventTypeName.REQUIRED_REPLY_APPROVAL,
    )


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_require_reply_approval_moderation_action_validates_threads(
    thread_factory, moderator_client, default_category
):
    thread = thread_factory(default_category, require_reply_approval=True)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "require_reply_approval", "threads": [thread.id]},
    )
    assert_contains(response, "Threads already require reply approval.")

    assert not ThreadEvent.objects.exists()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_remove_reply_approval_moderation_action_removes_threads_reply_approval(
    thread_factory, moderator_client, default_category
):
    thread = thread_factory(default_category, require_reply_approval=True)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "remove_reply_approval", "threads": [thread.id]},
    )
    assert response.status_code == 302
    assert response["location"] == reverse("misago:thread-list")

    thread.refresh_from_db()
    assert not thread.require_reply_approval
    assert thread.has_events

    ThreadEvent.objects.get(
        thread=thread,
        event_type=ThreadEventTypeName.REMOVED_REPLY_APPROVAL,
    )


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_remove_reply_approval_moderation_action_validates_threads(
    thread_factory, moderator_client, default_category
):
    thread = thread_factory(default_category)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "remove_reply_approval", "threads": [thread.id]},
    )
    assert_contains(response, "Threads already don&#x27;t require reply approval.")

    assert not ThreadEvent.objects.exists()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_move_moderation_action_moves_threads(
    thread_factory,
    moderator_client,
    moderators_group,
    default_category,
    sibling_category,
    mock_synchronize_categories,
):
    grant_category_group_permissions(
        sibling_category,
        moderators_group,
        CategoryPermission.SEE,
        CategoryPermission.BROWSE,
        CategoryPermission.START,
    )

    thread = thread_factory(default_category)

    threads_search.index_thread(thread)
    threads_search.index_post(thread.first_post, "lorem ipsum")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "move", "threads": [thread.id]},
    )
    assert_contains(response, "Move threads")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {
            "moderation": "move",
            "threads": [thread.id],
            "moderation-category": sibling_category.id,
            "confirm": True,
        },
    )
    assert response.status_code == 302
    assert response["location"] == reverse("misago:thread-list")

    thread.refresh_from_db()
    assert thread.category == sibling_category
    assert thread.has_events

    ThreadSearch.objects.get(thread=thread, category=sibling_category)
    PostSearch.objects.get(thread=thread, category=sibling_category)

    ThreadEvent.objects.get(
        thread=thread,
        event_type=ThreadEventTypeName.MOVED,
    )

    mock_synchronize_categories.delay.assert_called_once_with(
        UNORDERED([default_category.id, sibling_category.id])
    )


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_move_moderation_action_validates_other_category_choices_exist(
    thread_factory,
    moderator_client,
    default_category,
    mock_synchronize_categories,
):
    thread = thread_factory(default_category)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "move", "threads": [thread.id]},
    )
    assert_contains(response, "There are no other categories you can move threads to.")

    thread.refresh_from_db()
    assert thread.category == default_category
    assert not thread.has_events

    assert not ThreadEvent.objects.exists()

    mock_synchronize_categories.delay.assert_not_called()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_move_moderation_action_requires_category(
    thread_factory,
    moderator_client,
    moderators_group,
    default_category,
    sibling_category,
    mock_synchronize_categories,
):
    grant_category_group_permissions(
        sibling_category,
        moderators_group,
        CategoryPermission.SEE,
        CategoryPermission.BROWSE,
        CategoryPermission.START,
    )

    thread = thread_factory(default_category)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "move", "threads": [thread.id]},
    )
    assert_contains(response, "Move threads")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {
            "moderation": "move",
            "threads": [thread.id],
            "confirm": True,
        },
    )
    assert_contains(response, "This field is required.")

    thread.refresh_from_db()
    assert thread.category == default_category
    assert not thread.has_events

    assert not ThreadEvent.objects.exists()

    mock_synchronize_categories.delay.assert_not_called()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_move_moderation_action_validates_category_value(
    thread_factory,
    moderator_client,
    moderators_group,
    default_category,
    sibling_category,
    mock_synchronize_categories,
):
    grant_category_group_permissions(
        sibling_category,
        moderators_group,
        CategoryPermission.SEE,
        CategoryPermission.BROWSE,
        CategoryPermission.START,
    )

    thread = thread_factory(default_category)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "move", "threads": [thread.id]},
    )
    assert_contains(response, "Move threads")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {
            "moderation": "move",
            "threads": [thread.id],
            "moderation-category": "invalid",
            "confirm": True,
        },
    )
    assert_contains(response, "Select a valid choice.")

    thread.refresh_from_db()
    assert thread.category == default_category
    assert not thread.has_events

    assert not ThreadEvent.objects.exists()

    mock_synchronize_categories.delay.assert_not_called()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_move_moderation_action_validates_category_browse_permission(
    thread_factory,
    moderator_client,
    moderators_group,
    default_category,
    sibling_category,
    other_category,
    mock_synchronize_categories,
):
    grant_category_group_permissions(
        sibling_category,
        moderators_group,
        CategoryPermission.SEE,
        CategoryPermission.BROWSE,
    )
    grant_category_group_permissions(
        other_category,
        moderators_group,
        CategoryPermission.SEE,
    )

    thread = thread_factory(default_category)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "move", "threads": [thread.id]},
    )
    assert_contains(response, "Move threads")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {
            "moderation": "move",
            "threads": [thread.id],
            "moderation-category": other_category.id,
            "confirm": True,
        },
    )
    assert_contains(response, "Select a valid choice.")

    thread.refresh_from_db()
    assert thread.category == default_category
    assert not thread.has_events

    assert not ThreadEvent.objects.exists()

    mock_synchronize_categories.delay.assert_not_called()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_move_moderation_action_validates_category_moderator_permission(
    thread_factory,
    user_client,
    user,
    registered_group,
    default_category,
    sibling_category,
    other_category,
    mock_synchronize_categories,
):
    grant_category_group_permissions(
        sibling_category,
        registered_group,
        CategoryPermission.SEE,
        CategoryPermission.BROWSE,
    )
    grant_category_group_permissions(
        other_category,
        registered_group,
        CategoryPermission.SEE,
        CategoryPermission.BROWSE,
    )

    Moderator.objects.create(
        user=user,
        is_global=False,
        categories=[default_category.id, sibling_category.id],
    )

    thread = thread_factory(default_category)

    response = user_client.post(
        reverse("misago:thread-list"),
        {"moderation": "move", "threads": [thread.id]},
    )
    assert_contains(response, "Move threads")

    response = user_client.post(
        reverse("misago:thread-list"),
        {
            "moderation": "move",
            "threads": [thread.id],
            "moderation-category": other_category.id,
            "confirm": True,
        },
    )
    assert_contains(response, "Select a valid choice.")

    thread.refresh_from_db()
    assert thread.category == default_category
    assert not thread.has_events

    assert not ThreadEvent.objects.exists()

    mock_synchronize_categories.delay.assert_not_called()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_move_moderation_action_validates_category_type(
    thread_factory,
    moderator_client,
    moderators_group,
    default_category,
    sibling_category,
    other_category,
    mock_synchronize_categories,
):
    grant_category_group_permissions(
        sibling_category,
        moderators_group,
        CategoryPermission.SEE,
        CategoryPermission.BROWSE,
        CategoryPermission.START,
    )
    grant_category_group_permissions(
        other_category,
        moderators_group,
        CategoryPermission.SEE,
        CategoryPermission.BROWSE,
        CategoryPermission.START,
    )

    other_category.is_vanilla = True
    other_category.save()

    thread = thread_factory(default_category)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "move", "threads": [thread.id]},
    )
    assert_contains(response, "Move threads")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {
            "moderation": "move",
            "threads": [thread.id],
            "moderation-category": other_category.id,
            "confirm": True,
        },
    )
    assert_contains(response, "Select a valid choice.")

    thread.refresh_from_db()
    assert thread.category == default_category
    assert not thread.has_events

    assert not ThreadEvent.objects.exists()

    mock_synchronize_categories.delay.assert_not_called()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_move_moderation_action_validates_category_is_new(
    thread_factory,
    moderator_client,
    moderators_group,
    default_category,
    sibling_category,
    mock_synchronize_categories,
):
    grant_category_group_permissions(
        sibling_category,
        moderators_group,
        CategoryPermission.SEE,
        CategoryPermission.BROWSE,
        CategoryPermission.START,
    )

    thread = thread_factory(default_category)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "move", "threads": [thread.id]},
    )
    assert_contains(response, "Move threads")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {
            "moderation": "move",
            "threads": [thread.id],
            "moderation-category": default_category.id,
            "confirm": True,
        },
    )
    assert_contains(response, "Select a valid choice.")

    thread.refresh_from_db()
    assert thread.category == default_category
    assert not thread.has_events

    assert not ThreadEvent.objects.exists()

    mock_synchronize_categories.delay.assert_not_called()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_merge_moderation_action_merges_threads(
    moderator_client,
    default_category,
    thread,
    other_thread,
    mock_synchronize_categories,
    mock_delete_duplicate_watched_threads,
):
    threads_search.bulk_index_threads([thread, other_thread])
    threads_search.bulk_index_posts(
        [
            (thread.first_post, "lorem ipsum"),
            (other_thread.first_post, "lorem ipsum"),
        ]
    )

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "merge", "threads": [thread.id, other_thread.id]},
    )
    assert_contains(response, "Merge threads")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {
            "moderation": "merge",
            "threads": [thread.id, other_thread.id],
            "moderation-category": default_category.id,
            "moderation-title": "Merged thread",
            "confirm": "true",
        },
    )
    assert response.status_code == 302
    assert response["location"] == reverse("misago:thread-list")

    with pytest.raises(Thread.DoesNotExist):
        thread.refresh_from_db()

    with pytest.raises(Thread.DoesNotExist):
        other_thread.refresh_from_db()

    merged_thread = Thread.objects.get(slug="merged-thread")
    assert merged_thread.replies == 1

    ThreadSearch.objects.get(thread=merged_thread)

    with pytest.raises(ThreadSearch.DoesNotExist):
        ThreadSearch.objects.get(thread=thread)

    with pytest.raises(ThreadSearch.DoesNotExist):
        ThreadSearch.objects.get(thread=other_thread)

    PostSearch.objects.get(
        post=thread.first_post, thread=merged_thread, is_first_post=True
    )
    PostSearch.objects.get(
        post=other_thread.first_post, thread=merged_thread, is_first_post=False
    )

    assert (
        ThreadEvent.objects.filter(
            thread=merged_thread,
            event_type=ThreadEventTypeName.MERGED,
        ).count()
        == 2
    )

    mock_synchronize_categories.delay.assert_called_once_with([default_category.id])
    mock_delete_duplicate_watched_threads.delay.assert_called_once_with(
        merged_thread.id
    )


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_merge_moderation_action_merges_threads_without_conflicts(
    thread_reply_factory,
    poll_factory,
    moderator_client,
    default_category,
    thread,
    other_thread,
    mock_synchronize_categories,
    mock_delete_duplicate_watched_threads,
):
    solution = thread_reply_factory(thread, poster="Answer")
    select_thread_solution(thread, solution, user="JohnDoe")

    poll = poll_factory(other_thread)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "merge", "threads": [thread.id, other_thread.id]},
    )
    assert_contains(response, "Merge threads")
    assert_not_contains(response, "Solution")
    assert_not_contains(response, "Poll")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {
            "moderation": "merge",
            "threads": [thread.id, other_thread.id],
            "moderation-category": default_category.id,
            "moderation-title": "Merged thread",
            "confirm": "true",
        },
    )
    assert response.status_code == 302
    assert response["location"] == reverse("misago:thread-list")

    with pytest.raises(Thread.DoesNotExist):
        thread.refresh_from_db()

    with pytest.raises(Thread.DoesNotExist):
        other_thread.refresh_from_db()

    merged_thread = Thread.objects.get(slug="merged-thread")
    assert merged_thread.replies == 2
    assert merged_thread.solution == solution

    poll.refresh_from_db()
    assert poll.thread == merged_thread

    assert (
        ThreadEvent.objects.filter(
            thread=merged_thread,
            event_type=ThreadEventTypeName.MERGED,
        ).count()
        == 2
    )

    mock_synchronize_categories.delay.assert_called_once_with([default_category.id])
    mock_delete_duplicate_watched_threads.delay.assert_called_once_with(
        merged_thread.id
    )


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_merge_moderation_action_merges_threads_with_conflicts(
    thread_reply_factory,
    poll_factory,
    moderator_client,
    default_category,
    thread,
    other_thread,
    mock_synchronize_categories,
    mock_delete_duplicate_watched_threads,
):
    thread_solution = thread_reply_factory(thread, poster="Answer")
    other_thread_solution = thread_reply_factory(other_thread, poster="Answer")

    select_thread_solution(thread, thread_solution, user="JohnDoe")
    select_thread_solution(other_thread, other_thread_solution, user="JohnDoe")

    thread_poll = poll_factory(thread)
    other_thread_poll = poll_factory(other_thread)

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "merge", "threads": [thread.id, other_thread.id]},
    )
    assert_contains(response, "Merge threads")
    assert_contains(response, "Solution")
    assert_contains(response, "Poll")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {
            "moderation": "merge",
            "threads": [thread.id, other_thread.id],
            "moderation-category": default_category.id,
            "moderation-title": "Merged thread",
            "moderation-solution": thread.id,
            "moderation-poll": other_thread_poll.id,
            "confirm": "true",
        },
    )
    assert response.status_code == 302
    assert response["location"] == reverse("misago:thread-list")

    with pytest.raises(Thread.DoesNotExist):
        thread.refresh_from_db()

    with pytest.raises(Thread.DoesNotExist):
        other_thread.refresh_from_db()

    merged_thread = Thread.objects.get(slug="merged-thread")
    assert merged_thread.replies == 3
    assert merged_thread.solution == thread_solution

    other_thread_poll.refresh_from_db()
    assert other_thread_poll.thread == merged_thread

    with pytest.raises(Poll.DoesNotExist):
        thread_poll.refresh_from_db()

    assert (
        ThreadEvent.objects.filter(
            thread=merged_thread,
            event_type=ThreadEventTypeName.MERGED,
        ).count()
        == 2
    )

    mock_synchronize_categories.delay.assert_called_once_with([default_category.id])
    mock_delete_duplicate_watched_threads.delay.assert_called_once_with(
        merged_thread.id
    )


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_merge_moderation_action_merges_threads_with_moderation_options(
    moderator_client,
    default_category,
    thread,
    other_thread,
    mock_synchronize_categories,
    mock_delete_duplicate_watched_threads,
):
    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "merge", "threads": [thread.id, other_thread.id]},
    )
    assert_contains(response, "Merge threads")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {
            "moderation": "merge",
            "threads": [thread.id, other_thread.id],
            "moderation-category": default_category.id,
            "moderation-title": "Merged thread",
            "moderation-pin": ThreadPinned.EVERYWHERE,
            "moderation-is_hidden": "1",
            "moderation-is_locked": "1",
            "confirm": "true",
        },
    )
    assert response.status_code == 302
    assert response["location"] == reverse("misago:thread-list")

    with pytest.raises(Thread.DoesNotExist):
        thread.refresh_from_db()

    with pytest.raises(Thread.DoesNotExist):
        other_thread.refresh_from_db()

    merged_thread = Thread.objects.get(slug="merged-thread")
    assert merged_thread.replies == 1
    assert merged_thread.pinned == ThreadPinned.EVERYWHERE
    assert merged_thread.is_hidden
    assert merged_thread.is_locked

    assert (
        ThreadEvent.objects.filter(
            thread=merged_thread,
            event_type=ThreadEventTypeName.MERGED,
        ).count()
        == 2
    )

    mock_synchronize_categories.delay.assert_called_once_with([default_category.id])
    mock_delete_duplicate_watched_threads.delay.assert_called_once_with(
        merged_thread.id
    )


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_merge_moderation_action_validates_multiple_threads_are_selected(
    moderator_client,
    thread,
    mock_synchronize_categories,
    mock_delete_duplicate_watched_threads,
):
    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "merge", "threads": [thread.id]},
    )
    assert_contains(response, "Merge threads")
    assert_contains(response, "Select at least two threads to merge.")

    thread.refresh_from_db()

    assert not ThreadEvent.objects.exists()

    mock_synchronize_categories.delay.assert_not_called()
    mock_delete_duplicate_watched_threads.delay.assert_not_called()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_merge_moderation_action_validates_category_value(
    moderator_client,
    thread,
    other_thread,
    mock_synchronize_categories,
    mock_delete_duplicate_watched_threads,
):
    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "merge", "threads": [thread.id, other_thread.id]},
    )
    assert_contains(response, "Merge threads")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {
            "moderation": "merge",
            "threads": [thread.id, other_thread.id],
            "moderation-category": "invalid",
            "moderation-title": "Merged thread",
            "confirm": "true",
        },
    )
    assert_contains(response, "Select a valid choice.")

    thread.refresh_from_db()
    other_thread.refresh_from_db()

    assert not ThreadEvent.objects.exists()

    mock_synchronize_categories.delay.assert_not_called()
    mock_delete_duplicate_watched_threads.delay.assert_not_called()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_merge_moderation_action_validates_category_browse_permission(
    moderator_client,
    moderators_group,
    sibling_category,
    thread,
    other_thread,
    mock_synchronize_categories,
    mock_delete_duplicate_watched_threads,
):
    grant_category_group_permissions(
        sibling_category,
        moderators_group,
        CategoryPermission.SEE,
    )

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "merge", "threads": [thread.id, other_thread.id]},
    )
    assert_contains(response, "Merge threads")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {
            "moderation": "merge",
            "threads": [thread.id, other_thread.id],
            "moderation-category": sibling_category.id,
            "moderation-title": "Merged thread",
            "confirm": "true",
        },
    )
    assert_contains(response, "Select a valid choice.")

    thread.refresh_from_db()
    other_thread.refresh_from_db()

    assert not ThreadEvent.objects.exists()

    mock_synchronize_categories.delay.assert_not_called()
    mock_delete_duplicate_watched_threads.delay.assert_not_called()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_merge_moderation_action_validates_category_moderator_permission(
    user_client,
    user,
    registered_group,
    default_category,
    sibling_category,
    thread,
    other_thread,
    mock_synchronize_categories,
    mock_delete_duplicate_watched_threads,
):
    grant_category_group_permissions(
        sibling_category,
        registered_group,
        CategoryPermission.SEE,
        CategoryPermission.BROWSE,
    )

    Moderator.objects.create(
        user=user,
        is_global=False,
        categories=[default_category.id],
    )

    response = user_client.post(
        reverse("misago:thread-list"),
        {"moderation": "merge", "threads": [thread.id, other_thread.id]},
    )
    assert_contains(response, "Merge threads")

    response = user_client.post(
        reverse("misago:thread-list"),
        {
            "moderation": "merge",
            "threads": [thread.id, other_thread.id],
            "moderation-category": sibling_category.id,
            "moderation-title": "Merged thread",
            "confirm": "true",
        },
    )
    assert_contains(response, "Select a valid choice.")

    thread.refresh_from_db()
    other_thread.refresh_from_db()

    assert not ThreadEvent.objects.exists()

    mock_synchronize_categories.delay.assert_not_called()
    mock_delete_duplicate_watched_threads.delay.assert_not_called()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_merge_moderation_action_validates_category_type(
    moderator_client,
    moderators_group,
    sibling_category,
    thread,
    other_thread,
    mock_synchronize_categories,
    mock_delete_duplicate_watched_threads,
):
    grant_category_group_permissions(
        sibling_category,
        moderators_group,
        CategoryPermission.SEE,
        CategoryPermission.BROWSE,
        CategoryPermission.START,
    )

    sibling_category.is_vanilla = True
    sibling_category.save()

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "merge", "threads": [thread.id, other_thread.id]},
    )
    assert_contains(response, "Merge threads")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {
            "moderation": "merge",
            "threads": [thread.id, other_thread.id],
            "moderation-category": sibling_category.id,
            "moderation-title": "Merged thread",
            "confirm": "true",
        },
    )
    assert_contains(response, "Select a valid choice.")

    thread.refresh_from_db()
    other_thread.refresh_from_db()

    assert not ThreadEvent.objects.exists()

    mock_synchronize_categories.delay.assert_not_called()
    mock_delete_duplicate_watched_threads.delay.assert_not_called()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_merge_moderation_action_requires_thread_title(
    moderator_client,
    default_category,
    thread,
    other_thread,
    mock_synchronize_categories,
    mock_delete_duplicate_watched_threads,
):
    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "merge", "threads": [thread.id, other_thread.id]},
    )
    assert_contains(response, "Merge threads")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {
            "moderation": "merge",
            "threads": [thread.id, other_thread.id],
            "moderation-category": default_category.id,
            "confirm": "true",
        },
    )
    assert_contains(response, "This field is required.")

    thread.refresh_from_db()
    other_thread.refresh_from_db()

    assert not ThreadEvent.objects.exists()

    mock_synchronize_categories.delay.assert_not_called()
    mock_delete_duplicate_watched_threads.delay.assert_not_called()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_merge_moderation_action_validates_thread_title(
    moderator_client,
    default_category,
    thread,
    other_thread,
    mock_synchronize_categories,
    mock_delete_duplicate_watched_threads,
):
    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "merge", "threads": [thread.id, other_thread.id]},
    )
    assert_contains(response, "Merge threads")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {
            "moderation": "merge",
            "threads": [thread.id, other_thread.id],
            "moderation-category": default_category.id,
            "moderation-title": "Q",
            "confirm": "true",
        },
    )
    assert_contains(response, "Thread title should be at least 5 characters long")

    thread.refresh_from_db()
    other_thread.refresh_from_db()

    assert not ThreadEvent.objects.exists()

    mock_synchronize_categories.delay.assert_not_called()
    mock_delete_duplicate_watched_threads.delay.assert_not_called()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_merge_moderation_action_requires_conflict_resolution(
    thread_reply_factory,
    moderator_client,
    default_category,
    thread,
    other_thread,
    mock_synchronize_categories,
    mock_delete_duplicate_watched_threads,
):
    thread_solution = thread_reply_factory(thread, poster="Answer")
    other_thread_solution = thread_reply_factory(other_thread, poster="Answer")

    select_thread_solution(thread, thread_solution, user="JohnDoe")
    select_thread_solution(other_thread, other_thread_solution, user="JohnDoe")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "merge", "threads": [thread.id, other_thread.id]},
    )
    assert_contains(response, "Merge threads")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {
            "moderation": "merge",
            "threads": [thread.id, other_thread.id],
            "moderation-category": default_category.id,
            "moderation-title": "Merged thread",
            "confirm": "true",
        },
    )
    assert_contains(response, "This field is required.")

    thread.refresh_from_db()
    other_thread.refresh_from_db()

    assert not ThreadEvent.objects.exists()

    mock_synchronize_categories.delay.assert_not_called()
    mock_delete_duplicate_watched_threads.delay.assert_not_called()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_merge_moderation_action_validates_conflict_resolution(
    thread_reply_factory,
    moderator_client,
    default_category,
    thread,
    other_thread,
    mock_synchronize_categories,
    mock_delete_duplicate_watched_threads,
):
    thread_solution = thread_reply_factory(thread, poster="Answer")
    other_thread_solution = thread_reply_factory(other_thread, poster="Answer")

    select_thread_solution(thread, thread_solution, user="JohnDoe")
    select_thread_solution(other_thread, other_thread_solution, user="JohnDoe")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "merge", "threads": [thread.id, other_thread.id]},
    )
    assert_contains(response, "Merge threads")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {
            "moderation": "merge",
            "threads": [thread.id, other_thread.id],
            "moderation-category": default_category.id,
            "moderation-title": "Merged thread",
            "moderation-solution": max(thread.id, other_thread.id) + 1,
            "confirm": "true",
        },
    )
    assert_contains(response, "Select a valid choice.")

    thread.refresh_from_db()
    other_thread.refresh_from_db()

    assert not ThreadEvent.objects.exists()

    mock_synchronize_categories.delay.assert_not_called()
    mock_delete_duplicate_watched_threads.delay.assert_not_called()


@override_dynamic_settings(index_view="categories")
def test_thread_list_view_delete_moderation_action_deletes_threads(
    thread_factory, moderator_client, default_category, mock_synchronize_categories
):
    thread = thread_factory(default_category)

    threads_search.index_thread(thread)
    threads_search.index_post(thread.first_post, "lorem ipsum")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {"moderation": "delete", "threads": [thread.id]},
    )
    assert_contains(response, "Delete threads")

    response = moderator_client.post(
        reverse("misago:thread-list"),
        {
            "moderation": "delete",
            "threads": [thread.id],
            "confirm": "true",
        },
    )

    assert response.status_code == 302
    assert response["location"] == reverse("misago:thread-list")

    with pytest.raises(Thread.DoesNotExist):
        thread.refresh_from_db()

    with pytest.raises(ThreadSearch.DoesNotExist):
        ThreadSearch.objects.get()

    with pytest.raises(PostSearch.DoesNotExist):
        PostSearch.objects.get()

    mock_synchronize_categories.delay.assert_called_once_with([default_category.id])
