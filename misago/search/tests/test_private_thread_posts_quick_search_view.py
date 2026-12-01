import json

from django.urls import reverse

from ...privatethreads.models import PrivateThreadMember
from ...test import assert_contains, assert_not_contains
from ..models import SearchLog
from ..threads import threads_search


def test_private_thread_posts_quick_search_view_returns_error_404_if_request_is_not_htmx(
    client, private_thread
):
    response = client.get(
        reverse(
            "misago:private-thread-posts-quick-search",
            kwargs={"thread_id": private_thread.id},
        )
    )
    assert response.status_code == 404


def test_private_thread_posts_quick_search_view_returns_error_403_if_user_is_not_signed_in(
    client, private_thread
):
    response = client.get(
        reverse(
            "misago:private-thread-posts-quick-search",
            kwargs={"thread_id": private_thread.id},
        ),
        headers={"hx-request": "true"},
    )

    assert response.status_code == 403
    assert json.loads(response.content) == {
        "error": "Sign in to search private threads"
    }


def test_private_thread_posts_quick_search_view_returns_error_403_if_user_cant_search(
    user_client, user, user_private_thread
):
    user.group.can_search = False
    user.group.save()

    response = user_client.get(
        reverse(
            "misago:private-thread-posts-quick-search",
            kwargs={"thread_id": user_private_thread.id},
        ),
        headers={"hx-request": "true"},
    )

    assert response.status_code == 403
    assert json.loads(response.content) == {"error": "You can't search this site."}


def test_private_thread_posts_quick_search_view_returns_error_403_if_user_cant_use_private_threads(
    user_client, user, user_private_thread
):
    user.group.can_use_private_threads = False
    user.group.save()

    response = user_client.get(
        reverse(
            "misago:private-thread-posts-quick-search",
            kwargs={"thread_id": user_private_thread.id},
        ),
        headers={"hx-request": "true"},
    )

    assert response.status_code == 403
    assert json.loads(response.content) == {"error": "You can't use private threads."}


def test_private_thread_posts_quick_search_view_returns_error_404_if_thread_doesnt_exist(
    user_client,
):
    response = user_client.get(
        reverse("misago:private-thread-posts-quick-search", kwargs={"thread_id": 1}),
        headers={"hx-request": "true"},
    )

    assert response.status_code == 404


def test_private_thread_posts_quick_search_view_returns_error_404_if_user_cant_see_thread(
    user_client, private_thread
):
    response = user_client.get(
        reverse(
            "misago:private-thread-posts-quick-search",
            kwargs={"thread_id": private_thread.id},
        ),
        headers={"hx-request": "true"},
    )

    assert response.status_code == 404


def test_private_thread_posts_quick_search_view_returns_error_404_if_thread_type_is_wrong(
    user_client, thread
):
    response = user_client.get(
        reverse(
            "misago:private-thread-posts-quick-search", kwargs={"thread_id": thread.id}
        ),
        headers={"hx-request": "true"},
    )

    assert response.status_code == 404


def test_private_thread_posts_quick_search_view_shows_user_result(
    user_client, user_private_thread
):
    threads_search.index_thread(user_private_thread)
    threads_search.index_post(user_private_thread.first_post, "Lorem ipsum")

    response = user_client.get(
        reverse(
            "misago:private-thread-posts-quick-search",
            kwargs={"thread_id": user_private_thread.id},
        )
        + "?query=lorem",
        headers={"hx-request": "true"},
    )

    assert_contains(
        response,
        reverse("misago:post", kwargs={"post_id": user_private_thread.first_post.id}),
    )
    assert_not_contains(response, "No posts found")


def test_private_thread_posts_quick_search_view_shows_deleted_user_result(
    user_client, user, private_thread
):
    PrivateThreadMember.objects.create(user=user, thread=private_thread)

    threads_search.index_thread(private_thread)
    threads_search.index_post(private_thread.first_post, "Lorem ipsum")
    response = user_client.get(
        reverse(
            "misago:private-thread-posts-quick-search",
            kwargs={"thread_id": private_thread.id},
        )
        + "?query=lorem",
        headers={"hx-request": "true"},
    )

    assert_contains(
        response,
        reverse("misago:post", kwargs={"post_id": private_thread.first_post.id}),
    )
    assert_not_contains(response, "No posts found")


def test_private_thread_posts_quick_search_view_shows_no_results_page(
    user_client, user_private_thread
):
    response = user_client.get(
        reverse(
            "misago:private-thread-posts-quick-search",
            kwargs={"thread_id": user_private_thread.id},
        )
        + "?query=test",
        headers={"hx-request": "true"},
    )

    assert_contains(response, "No posts found")


def test_private_thread_posts_quick_search_view_shows_error_if_query_is_empty(
    user_client, user_private_thread
):
    response = user_client.get(
        reverse(
            "misago:private-thread-posts-quick-search",
            kwargs={"thread_id": user_private_thread.id},
        ),
        headers={"hx-request": "true"},
    )

    assert response.status_code == 403
    assert json.loads(response.content) == {"error": "Enter a search query."}


def test_private_thread_posts_quick_search_view_shows_error_if_query_is_invalid(
    user_client, user_private_thread
):
    response = user_client.get(
        reverse(
            "misago:private-thread-posts-quick-search",
            kwargs={"thread_id": user_private_thread.id},
        )
        + "?query=-lorem",
        headers={"hx-request": "true"},
    )

    assert response.status_code == 403
    assert json.loads(response.content) == {"error": "This search query is too broad."}


def test_private_thread_posts_quick_search_view_logs_user_search(
    user_client, user, user_private_thread
):
    threads_search.index_thread(user_private_thread)
    threads_search.index_post(user_private_thread.first_post, "Lorem ipsum")

    response = user_client.get(
        reverse(
            "misago:private-thread-posts-quick-search",
            kwargs={"thread_id": user_private_thread.id},
        )
        + "?query=lorem",
        headers={"hx-request": "true"},
    )

    assert_contains(
        response,
        reverse("misago:post", kwargs={"post_id": user_private_thread.first_post.id}),
    )
    assert_not_contains(response, "No posts found")

    search_log = SearchLog.objects.get(user=user)
    assert search_log.search_query == "lorem"
    assert search_log.ip_address
    assert not search_log.is_public


def test_private_thread_posts_quick_search_view_throttles_user_search(
    user_client, user, user_private_thread
):
    SearchLog.objects.create(
        user=user,
        ip_address="127.0.0.1",
        search_query="lorem",
    )

    threads_search.index_thread(user_private_thread)
    threads_search.index_post(user_private_thread.first_post, "Lorem ipsum")

    response = user_client.get(
        reverse(
            "misago:private-thread-posts-quick-search",
            kwargs={"thread_id": user_private_thread.id},
        )
        + "?query=lorem",
        headers={"hx-request": "true"},
    )

    assert_not_contains(
        response,
        reverse("misago:post", kwargs={"post_id": user_private_thread.first_post.id}),
    )
    assert_not_contains(response, "No posts found")
    assert_contains(response, " Wait 5 seconds before searching again.")


def test_private_thread_posts_quick_search_view_doesnt_throttle_user_with_permission(
    user_client, user, user_private_thread
):
    SearchLog.objects.create(
        user=user,
        ip_address="127.0.0.1",
        search_query="lorem",
    )

    user.group.bypass_search_throttling = True
    user.group.save()

    threads_search.index_thread(user_private_thread)
    threads_search.index_post(user_private_thread.first_post, "Lorem ipsum")

    response = user_client.get(
        reverse(
            "misago:private-thread-posts-quick-search",
            kwargs={"thread_id": user_private_thread.id},
        )
        + "?query=lorem",
        headers={"hx-request": "true"},
    )

    assert_contains(
        response,
        reverse("misago:post", kwargs={"post_id": user_private_thread.first_post.id}),
    )
    assert_not_contains(response, "No posts found")
    assert_not_contains(response, "Search limit reached")
