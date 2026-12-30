import pytest
from django.urls import reverse

from ...permissions.enums import CanHideOwnPostEdits, CanSeePostEdits
from ...test import assert_contains, assert_not_contains
from ..create import create_post_edit
from ..models import PostEdit


def test_private_thread_post_edit_delete_view_deletes_only_post_edit_on_post(
    thread_reply_factory, user_client, registered_group, user, other_user_private_thread
):
    registered_group.can_hide_own_post_edits = CanHideOwnPostEdits.DELETE
    registered_group.save()

    post = thread_reply_factory(other_user_private_thread, poster=user)

    post_edit = create_post_edit(
        post=post,
        user=user,
        old_content="Lorem ipsum",
        new_content=post.content,
    )

    response = user_client.post(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
                "post_id": post.id,
                "post_edit_id": post_edit.id,
            },
        ),
    )
    assert response.status_code == 302
    assert response["location"] == reverse(
        "misago:private-thread-post-edits",
        kwargs={
            "thread_id": other_user_private_thread.id,
            "slug": other_user_private_thread.slug,
            "post_id": post.id,
            "page": 1,
        },
    )

    with pytest.raises(PostEdit.DoesNotExist):
        post_edit.refresh_from_db()


def test_private_thread_post_edit_delete_view_deletes_only_post_edit_on_post_in_htmx(
    thread_reply_factory, user_client, registered_group, user, other_user_private_thread
):
    registered_group.can_hide_own_post_edits = CanHideOwnPostEdits.DELETE
    registered_group.save()

    post = thread_reply_factory(other_user_private_thread, poster=user)

    post_edit = create_post_edit(
        post=post,
        user=user,
        old_content="Lorem ipsum",
        new_content=post.content,
    )

    response = user_client.post(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
                "post_id": post.id,
                "post_edit_id": post_edit.id,
            },
        ),
        headers={"hx-request": "true"},
    )
    assert_contains(response, "This post has no edit history.")

    with pytest.raises(PostEdit.DoesNotExist):
        post_edit.refresh_from_db()


def test_private_thread_post_edit_delete_view_deletes_only_post_edit_on_post_in_modal(
    thread_reply_factory, user_client, registered_group, user, other_user_private_thread
):
    registered_group.can_hide_own_post_edits = CanHideOwnPostEdits.DELETE
    registered_group.save()

    post = thread_reply_factory(other_user_private_thread, poster=user)

    post_edit = create_post_edit(
        post=post,
        user=user,
        old_content="Lorem ipsum",
        new_content=post.content,
    )

    response = user_client.post(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
                "post_id": post.id,
                "post_edit_id": post_edit.id,
            },
        )
        + "?modal=true",
        headers={"hx-request": "true"},
    )
    assert_contains(response, "This post has no edit history.")

    with pytest.raises(PostEdit.DoesNotExist):
        post_edit.refresh_from_db()


def test_private_thread_post_edit_delete_view_deletes_first_post_edit_on_post(
    thread_reply_factory, user_client, registered_group, user, other_user_private_thread
):
    registered_group.can_hide_own_post_edits = CanHideOwnPostEdits.DELETE
    registered_group.save()

    post = thread_reply_factory(other_user_private_thread, poster=user)

    post_edit = create_post_edit(
        post=post,
        user=user,
        old_content="Lorem ipsum",
        new_content=post.content,
    )
    create_post_edit(
        post=post,
        user=user,
        old_content="Other post edit",
        new_content=post.content,
    )

    response = user_client.post(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
                "post_id": post.id,
                "post_edit_id": post_edit.id,
            },
        ),
    )
    assert response.status_code == 302
    assert response["location"] == reverse(
        "misago:private-thread-post-edits",
        kwargs={
            "thread_id": other_user_private_thread.id,
            "slug": other_user_private_thread.slug,
            "post_id": post.id,
            "page": 1,
        },
    )

    with pytest.raises(PostEdit.DoesNotExist):
        post_edit.refresh_from_db()


def test_private_thread_post_edit_delete_view_deletes_first_post_edit_on_post_in_htmx(
    thread_reply_factory, user_client, registered_group, user, other_user_private_thread
):
    registered_group.can_hide_own_post_edits = CanHideOwnPostEdits.DELETE
    registered_group.save()

    post = thread_reply_factory(other_user_private_thread, poster=user)

    post_edit = create_post_edit(
        post=post,
        user=user,
        old_content="Lorem ipsum",
        new_content=post.content,
    )
    other_post_edit = create_post_edit(
        post=post,
        user=user,
        old_content="Other post edit",
        new_content=post.content,
    )

    response = user_client.post(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
                "post_id": post.id,
                "post_edit_id": post_edit.id,
            },
        ),
        headers={"hx-request": "true"},
    )
    assert_contains(response, other_post_edit.old_content)

    with pytest.raises(PostEdit.DoesNotExist):
        post_edit.refresh_from_db()


def test_private_thread_post_edit_delete_view_deletes_first_post_edit_on_post_in_modal(
    thread_reply_factory, user_client, registered_group, user, other_user_private_thread
):
    registered_group.can_hide_own_post_edits = CanHideOwnPostEdits.DELETE
    registered_group.save()

    post = thread_reply_factory(other_user_private_thread, poster=user)

    post_edit = create_post_edit(
        post=post,
        user=user,
        old_content="Lorem ipsum",
        new_content=post.content,
    )
    other_post_edit = create_post_edit(
        post=post,
        user=user,
        old_content="Other post edit",
        new_content=post.content,
    )

    response = user_client.post(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
                "post_id": post.id,
                "post_edit_id": post_edit.id,
            },
        )
        + "?modal=true",
        headers={"hx-request": "true"},
    )
    assert_contains(response, other_post_edit.old_content)

    with pytest.raises(PostEdit.DoesNotExist):
        post_edit.refresh_from_db()


def test_private_thread_post_edit_delete_view_deletes_last_post_edit_on_post(
    thread_reply_factory, user_client, registered_group, user, other_user_private_thread
):
    registered_group.can_hide_own_post_edits = CanHideOwnPostEdits.DELETE
    registered_group.save()

    post = thread_reply_factory(other_user_private_thread, poster=user)

    create_post_edit(
        post=post,
        user=user,
        old_content="Other post edit",
        new_content=post.content,
    )
    post_edit = create_post_edit(
        post=post,
        user=user,
        old_content="Lorem ipsum",
        new_content=post.content,
    )

    response = user_client.post(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
                "post_id": post.id,
                "post_edit_id": post_edit.id,
            },
        ),
    )
    assert response.status_code == 302
    assert response["location"] == reverse(
        "misago:private-thread-post-edits",
        kwargs={
            "thread_id": other_user_private_thread.id,
            "slug": other_user_private_thread.slug,
            "post_id": post.id,
            "page": 1,
        },
    )

    with pytest.raises(PostEdit.DoesNotExist):
        post_edit.refresh_from_db()


def test_private_thread_post_edit_delete_view_deletes_last_post_edit_on_post_in_htmx(
    thread_reply_factory, user_client, registered_group, user, other_user_private_thread
):
    registered_group.can_hide_own_post_edits = CanHideOwnPostEdits.DELETE
    registered_group.save()

    post = thread_reply_factory(other_user_private_thread, poster=user)

    other_post_edit = create_post_edit(
        post=post,
        user=user,
        old_content="Other post edit",
        new_content=post.content,
    )
    post_edit = create_post_edit(
        post=post,
        user=user,
        old_content="Lorem ipsum",
        new_content=post.content,
    )

    response = user_client.post(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
                "post_id": post.id,
                "post_edit_id": post_edit.id,
            },
        ),
        headers={"hx-request": "true"},
    )
    assert_contains(response, other_post_edit.old_content)

    with pytest.raises(PostEdit.DoesNotExist):
        post_edit.refresh_from_db()


def test_private_thread_post_edit_delete_view_deletes_last_post_edit_on_post_in_modal(
    thread_reply_factory, user_client, registered_group, user, other_user_private_thread
):
    registered_group.can_hide_own_post_edits = CanHideOwnPostEdits.DELETE
    registered_group.save()

    post = thread_reply_factory(other_user_private_thread, poster=user)

    other_post_edit = create_post_edit(
        post=post,
        user=user,
        old_content="Other post edit",
        new_content=post.content,
    )
    post_edit = create_post_edit(
        post=post,
        user=user,
        old_content="Lorem ipsum",
        new_content=post.content,
    )

    response = user_client.post(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
                "post_id": post.id,
                "post_edit_id": post_edit.id,
            },
        )
        + "?modal=true",
        headers={"hx-request": "true"},
    )
    assert_contains(response, other_post_edit.old_content)

    with pytest.raises(PostEdit.DoesNotExist):
        post_edit.refresh_from_db()


def test_private_thread_post_edit_delete_view_deletes_last_post_edit_on_post(
    thread_reply_factory, user_client, registered_group, user, other_user_private_thread
):
    registered_group.can_hide_own_post_edits = CanHideOwnPostEdits.DELETE
    registered_group.save()

    post = thread_reply_factory(other_user_private_thread, poster=user)

    create_post_edit(
        post=post,
        user=user,
        old_content="Previous post edit",
        new_content=post.content,
    )
    post_edit = create_post_edit(
        post=post,
        user=user,
        old_content="Lorem ipsum",
        new_content=post.content,
    )
    create_post_edit(
        post=post,
        user=user,
        old_content="Next post edit",
        new_content=post.content,
    )

    response = user_client.post(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
                "post_id": post.id,
                "post_edit_id": post_edit.id,
            },
        ),
    )
    assert response.status_code == 302
    assert response["location"] == reverse(
        "misago:private-thread-post-edits",
        kwargs={
            "thread_id": other_user_private_thread.id,
            "slug": other_user_private_thread.slug,
            "post_id": post.id,
            "page": 2,
        },
    )

    with pytest.raises(PostEdit.DoesNotExist):
        post_edit.refresh_from_db()


def test_private_thread_post_edit_delete_view_deletes_last_post_edit_on_post_in_htmx(
    thread_reply_factory, user_client, registered_group, user, other_user_private_thread
):
    registered_group.can_hide_own_post_edits = CanHideOwnPostEdits.DELETE
    registered_group.save()

    post = thread_reply_factory(other_user_private_thread, poster=user)

    previous_post_edit = create_post_edit(
        post=post,
        user=user,
        old_content="Previous post edit",
        new_content=post.content,
    )
    post_edit = create_post_edit(
        post=post,
        user=user,
        old_content="Lorem ipsum",
        new_content=post.content,
    )
    next_post_edit = create_post_edit(
        post=post,
        user=user,
        old_content="Next post edit",
        new_content=post.content,
    )

    response = user_client.post(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
                "post_id": post.id,
                "post_edit_id": post_edit.id,
            },
        ),
        headers={"hx-request": "true"},
    )
    assert_not_contains(response, previous_post_edit.old_content)
    assert_contains(response, next_post_edit.old_content)

    with pytest.raises(PostEdit.DoesNotExist):
        post_edit.refresh_from_db()


def test_private_thread_post_edit_delete_view_deletes_middle_post_edit_on_post_in_modal(
    thread_reply_factory, user_client, registered_group, user, other_user_private_thread
):
    registered_group.can_hide_own_post_edits = CanHideOwnPostEdits.DELETE
    registered_group.save()

    post = thread_reply_factory(other_user_private_thread, poster=user)

    previous_post_edit = create_post_edit(
        post=post,
        user=user,
        old_content="Previous post edit",
        new_content=post.content,
    )
    post_edit = create_post_edit(
        post=post,
        user=user,
        old_content="Lorem ipsum",
        new_content=post.content,
    )
    next_post_edit = create_post_edit(
        post=post,
        user=user,
        old_content="Next post edit",
        new_content=post.content,
    )

    response = user_client.post(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
                "post_id": post.id,
                "post_edit_id": post_edit.id,
            },
        )
        + "?modal=true",
        headers={"hx-request": "true"},
    )
    assert_not_contains(response, previous_post_edit.old_content)
    assert_contains(response, next_post_edit.old_content)

    with pytest.raises(PostEdit.DoesNotExist):
        post_edit.refresh_from_db()


def test_private_thread_post_edit_delete_view_shows_confirmation_page_on_get_request(
    thread_reply_factory, user_client, registered_group, user, other_user_private_thread
):
    registered_group.can_hide_own_post_edits = CanHideOwnPostEdits.DELETE
    registered_group.save()

    post = thread_reply_factory(other_user_private_thread, poster=user)

    post_edit = create_post_edit(
        post=post,
        user=user,
        old_content="Lorem ipsum",
        new_content=post.content,
    )

    response = user_client.get(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
                "post_id": post.id,
                "post_edit_id": post_edit.id,
            },
        ),
    )
    assert_contains(response, "Are you sure you want to delete this edit?")


def test_private_thread_post_edit_delete_view_shows_error_403_if_post_edit_cant_be_deleted(
    thread_reply_factory, user_client, user, other_user_private_thread
):
    post = thread_reply_factory(other_user_private_thread, poster=user)

    post_edit = create_post_edit(
        post=post,
        user=user,
        old_content="Lorem ipsum",
        new_content=post.content,
    )

    response = user_client.post(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
                "post_id": post.id,
                "post_edit_id": post_edit.id,
            },
        ),
    )
    assert_contains(
        response,
        "You can&#x27;t delete post edits.",
        status_code=403,
    )


def test_private_thread_post_edit_delete_view_shows_login_required_page_to_anonymous_user(
    client, other_user_private_thread
):
    post = other_user_private_thread.first_post

    response = client.get(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
                "post_id": post.id,
                "post_edit_id": 1,
            },
        ),
    )
    assert_contains(response, "Sign in to view private threads", status_code=401)


def test_private_thread_post_edit_delete_view_returns_error_403_if_user_has_no_private_threads_permission(
    user_client, registered_group, other_user_private_thread
):
    registered_group.can_use_private_threads = False
    registered_group.save()

    post = other_user_private_thread.first_post

    response = user_client.get(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
                "post_id": post.id,
                "post_edit_id": 1,
            },
        ),
    )
    assert_contains(response, "You can&#x27;t use private threads.", status_code=403)


def test_private_thread_post_edit_delete_view_returns_error_404_if_thread_doesnt_exist(
    user_client,
):
    response = user_client.get(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": 1,
                "slug": "doesnt-exist",
                "post_id": 1,
                "post_edit_id": 1,
            },
        ),
    )
    assert response.status_code == 404


def test_private_thread_post_edit_delete_view_returns_error_404_if_user_cant_see_thread(
    thread_reply_factory, user_client, user, private_thread
):
    post = thread_reply_factory(private_thread, poster=user)
    post_edit = create_post_edit(post=post, user=user)

    response = user_client.get(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": private_thread.id,
                "slug": private_thread.slug,
                "post_id": post.id,
                "post_edit_id": post_edit.id,
            },
        ),
    )
    assert response.status_code == 404


def test_private_thread_post_edit_delete_view_returns_error_404_if_thread_post_doesnt_exist(
    user_client, other_user_private_thread
):
    response = user_client.get(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
                "post_id": 1,
                "post_edit_id": 1,
            },
        ),
    )
    assert response.status_code == 404


def test_private_thread_post_edit_delete_view_returns_error_404_if_thread_post_belongs_to_other_thread(
    user_client, other_user_private_thread, user_private_thread
):
    response = user_client.get(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
                "post_id": user_private_thread.first_post_id,
                "post_edit_id": 1,
            },
        ),
    )
    assert response.status_code == 404


@pytest.mark.xfail(reason="missing moderation perms in private threads")
def test_private_thread_post_edit_delete_view_returns_error_404_if_user_cant_see_thread_post(
    thread_reply_factory, user_client, user, other_user_private_thread
):
    post = thread_reply_factory(other_user_private_thread, is_unapproved=True)
    post_edit = create_post_edit(post=post, user=user)

    response = user_client.get(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
                "post_id": post.id,
                "post_edit_id": post_edit.id,
            },
        ),
    )
    assert response.status_code == 404


def test_private_thread_post_edit_delete_view_returns_error_403_if_user_cant_see_thread_post_contents(
    thread_reply_factory, user_client, user, other_user_private_thread
):
    post = thread_reply_factory(other_user_private_thread, is_hidden=True)
    post_edit = create_post_edit(post=post, user=user)

    response = user_client.get(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
                "post_id": post.id,
                "post_edit_id": post_edit.id,
            },
        ),
    )
    assert_contains(
        response, "You can&#x27;t see this post&#x27;s contents.", status_code=403
    )


def test_private_thread_post_edit_delete_view_returns_error_403_if_user_cant_see_other_users_post_edits_history(
    thread_reply_factory, user_client, registered_group, user, other_user_private_thread
):
    registered_group.can_see_others_post_edits = CanSeePostEdits.NEVER
    registered_group.save()

    post = thread_reply_factory(other_user_private_thread)
    post_edit = create_post_edit(post=post, user=user)

    response = user_client.get(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
                "post_id": post.id,
                "post_edit_id": post_edit.id,
            },
        ),
    )
    assert_contains(
        response, "You can&#x27;t see this post&#x27;s edit history.", status_code=403
    )


def test_private_thread_post_edit_delete_view_returns_error_403_if_user_can_see_other_users_post_edits_count_only(
    thread_reply_factory, user_client, registered_group, user, other_user_private_thread
):
    registered_group.can_see_others_post_edits = CanSeePostEdits.COUNT
    registered_group.save()

    post = thread_reply_factory(other_user_private_thread)
    post_edit = create_post_edit(post=post, user=user)

    response = user_client.get(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": other_user_private_thread.id,
                "slug": other_user_private_thread.slug,
                "post_id": post.id,
                "post_edit_id": post_edit.id,
            },
        ),
    )
    assert_contains(
        response, "You can&#x27;t see this post&#x27;s edit history.", status_code=403
    )


def test_private_thread_post_edit_delete_view_returns_error_404_if_post_is_in_thread(
    thread_reply_factory, user_client, user, thread
):
    post = thread_reply_factory(thread)
    post_edit = create_post_edit(post=post, user=user)

    response = user_client.get(
        reverse(
            "misago:private-thread-post-edit-delete",
            kwargs={
                "thread_id": thread.id,
                "slug": thread.slug,
                "post_id": post.id,
                "post_edit_id": post_edit.id,
            },
        ),
    )
    assert response.status_code == 404
