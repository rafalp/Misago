from datetime import timedelta

from django.utils import timezone

from ..enums import SearchMode, SearchSort
from ..models import PostSearch, ThreadSearch
from ..query import parse_search_query
from ..threads import threads_search


def test_threads_search_search_threads_calls_backend(
    mocker, user_permissions, user, default_category, thread
):
    mock_search_threads = mocker.patch.object(
        threads_search.backend,
        "search_threads",
        autospec=True,
        return_value=[1, 3, 4],
    )

    search_query = parse_search_query("lorem ipsum")
    after = timezone.now() - timedelta(minutes=60)
    before = timezone.now() - timedelta(minutes=30)

    result = threads_search.search_threads(
        search_query,
        user_permissions,
        categories=[default_category],
        threads=[thread],
        users=[user],
        after=after,
        before=before,
        mode=SearchMode.POSTS,
        order_by=SearchSort.NEWEST,
        long_excerpts=False,
        offset=50,
        limit=20,
        extra=True,
    )

    assert result == [1, 3, 4]

    mock_search_threads.assert_called_once_with(
        search_query,
        user_permissions,
        categories=[default_category],
        threads=[thread],
        users=[user],
        after=after,
        before=before,
        mode=SearchMode.POSTS,
        order_by=SearchSort.NEWEST,
        long_excerpts=False,
        offset=50,
        limit=20,
        extra=True,
    )


def test_threads_search_search_private_threads_calls_backend(
    mocker, user_permissions, user, thread
):
    mock_search_private_threads = mocker.patch.object(
        threads_search.backend,
        "search_private_threads",
        autospec=True,
        return_value=[1, 3, 4],
    )

    search_query = parse_search_query("lorem ipsum")
    after = timezone.now() - timedelta(minutes=60)
    before = timezone.now() - timedelta(minutes=30)

    result = threads_search.search_private_threads(
        search_query,
        user_permissions,
        threads=[thread],
        users=[user],
        after=after,
        before=before,
        mode=SearchMode.POSTS,
        order_by=SearchSort.NEWEST,
        long_excerpts=False,
        offset=50,
        limit=20,
        extra=True,
    )

    assert result == [1, 3, 4]

    mock_search_private_threads.assert_called_once_with(
        search_query,
        user_permissions,
        threads=[thread],
        users=[user],
        after=after,
        before=before,
        mode=SearchMode.POSTS,
        order_by=SearchSort.NEWEST,
        long_excerpts=False,
        offset=50,
        limit=20,
        extra=True,
    )


def test_threads_search_index_thread_calls_backend(mocker, thread):
    mock_index_threads = mocker.patch.object(
        threads_search.backend,
        "index_threads",
        autospec=True,
        return_value=1,
    )

    assert threads_search.index_thread(thread) == 1
    mock_index_threads.assert_called_once_with([thread])


def test_threads_search_bulk_index_threads_calls_backend(mocker, thread, user_thread):
    mock_index_threads = mocker.patch.object(
        threads_search.backend,
        "index_threads",
        autospec=True,
        return_value=2,
    )

    assert threads_search.bulk_index_threads([thread, user_thread]) == 2
    mock_index_threads.assert_called_once_with([thread, user_thread])


def test_threads_search_index_post_calls_backend(mocker, post):
    mock_index_posts = mocker.patch.object(
        threads_search.backend,
        "index_posts",
        autospec=True,
        return_value=1,
    )

    assert threads_search.index_post(post, "Search document") == 1
    mock_index_posts.assert_called_once_with([(post, "Search document")])


def test_threads_search_bulk_index_posts_calls_backend(mocker, post, reply):
    mock_index_posts = mocker.patch.object(
        threads_search.backend,
        "index_posts",
        autospec=True,
        return_value=2,
    )

    assert (
        threads_search.bulk_index_posts(
            [
                (post, "Search document 1"),
                (reply, "Search document 2"),
            ]
        )
        == 2
    )

    mock_index_posts.assert_called_once_with(
        [
            (post, "Search document 1"),
            (reply, "Search document 2"),
        ]
    )


def test_threads_search_update_thread_first_post_calls_backend(mocker, thread):
    mock_update_thread_first_post = mocker.patch.object(
        threads_search.backend,
        "update_thread_first_post",
        autospec=True,
        return_value=1,
    )

    assert threads_search.update_thread_first_post(thread) == 1
    mock_update_thread_first_post.assert_called_once_with(thread)


def test_threads_search_update_thread_title_calls_backend(mocker, thread):
    mock_update_thread_title = mocker.patch.object(
        threads_search.backend,
        "update_thread_title",
        autospec=True,
        return_value=1,
    )

    assert threads_search.update_thread_title(thread) == 1
    mock_update_thread_title.assert_called_once_with(thread)


def test_threads_search_update_thread_members_calls_backend(
    mocker, thread, user, other_user
):
    # We are using a mock because in default search backend this is noop
    mock_update_thread_members = mocker.patch.object(
        threads_search.backend,
        "update_thread_members",
        autospec=True,
        return_value=12,
    )

    assert threads_search.update_thread_members(thread, [user.id, other_user.id]) == 12
    mock_update_thread_members.assert_called_once_with(thread, [user.id, other_user.id])


def test_threads_search_update_thread_calls_backend(mocker, thread):
    mock_update_threads = mocker.patch.object(
        threads_search.backend,
        "update_threads",
        autospec=True,
        return_value=12,
    )

    assert (
        threads_search.update_thread(
            thread, {"is_unapproved": False, "is_hidden": False}
        )
        == 12
    )

    mock_update_threads.assert_called_once_with(
        {"is_unapproved": False, "is_hidden": False},
        categories=None,
        threads=[thread],
        starters=None,
    )


def test_threads_search_update_post_calls_backend(mocker, post):
    mock_update_posts = mocker.patch.object(
        threads_search.backend,
        "update_posts",
        autospec=True,
        return_value=12,
    )

    assert (
        threads_search.update_post(post, {"is_unapproved": False, "is_hidden": False})
        == 12
    )

    mock_update_posts.assert_called_once_with(
        {"is_unapproved": False, "is_hidden": False},
        categories=None,
        threads=None,
        posts=[post],
        posters=None,
    )


def test_threads_search_bulk_update_thread_posts_calls_backend(mocker, thread):
    mock_update_posts = mocker.patch.object(
        threads_search.backend,
        "update_posts",
        autospec=True,
        return_value=12,
    )

    assert (
        threads_search.bulk_update_thread_posts(
            thread, {"is_unapproved": False, "is_hidden": False}
        )
        == 12
    )

    mock_update_posts.assert_called_once_with(
        {"is_unapproved": False, "is_hidden": False},
        categories=None,
        threads=[thread],
        posts=None,
        posters=None,
    )


def test_threads_search_bulk_update_threads_calls_backend(mocker, thread):
    mock_update_threads = mocker.patch.object(
        threads_search.backend,
        "update_threads",
        autospec=True,
        return_value=12,
    )

    assert (
        threads_search.bulk_update_threads(
            {"is_unapproved": False, "is_hidden": False}, threads=[thread]
        )
        == 12
    )

    mock_update_threads.assert_called_once_with(
        {"is_unapproved": False, "is_hidden": False},
        categories=None,
        threads=[thread],
        starters=None,
    )


def test_threads_search_bulk_update_posts_calls_backend(mocker, thread):
    mock_update_posts = mocker.patch.object(
        threads_search.backend,
        "update_posts",
        autospec=True,
        return_value=12,
    )

    assert (
        threads_search.bulk_update_posts(
            {"is_unapproved": False, "is_hidden": False}, threads=[thread]
        )
        == 12
    )

    mock_update_posts.assert_called_once_with(
        {"is_unapproved": False, "is_hidden": False},
        categories=None,
        threads=[thread],
        posts=None,
        posters=None,
    )


def test_threads_search_move_category_data_updates_related_search_data(
    thread_factory,
    thread_reply_factory,
    default_category,
    sibling_category,
    other_category,
):
    thread = thread_factory(default_category)
    other_thread = thread_factory(other_category)

    post = thread_reply_factory(thread)
    other_post = thread_reply_factory(other_thread)

    threads_search.bulk_index_threads([thread, other_thread])
    threads_search.bulk_index_posts(
        [
            (post, post.content),
            (other_post, other_post.content),
        ]
    )

    ThreadSearch.objects.get(thread=thread, category=default_category)
    PostSearch.objects.get(post=post, category=default_category)

    ThreadSearch.objects.get(thread=other_thread, category=other_category)
    PostSearch.objects.get(post=other_post, category=other_category)

    threads_search.move_category_data(default_category, sibling_category)

    ThreadSearch.objects.get(thread=thread, category=sibling_category)
    PostSearch.objects.get(post=post, category=sibling_category)

    ThreadSearch.objects.get(thread=other_thread, category=other_category)
    PostSearch.objects.get(post=other_post, category=other_category)


def test_threads_search_bulk_move_categories_data_updates_related_search_data(
    thread_factory,
    thread_reply_factory,
    default_category,
    sibling_category,
    other_category,
):
    thread = thread_factory(default_category)
    other_thread = thread_factory(sibling_category)

    post = thread_reply_factory(thread)
    other_post = thread_reply_factory(other_thread)

    threads_search.bulk_index_threads([thread, other_thread])
    threads_search.bulk_index_posts(
        [
            (post, post.content),
            (other_post, other_post.content),
        ]
    )

    ThreadSearch.objects.get(thread=thread, category=default_category)
    PostSearch.objects.get(post=post, category=default_category)

    ThreadSearch.objects.get(thread=other_thread, category=sibling_category)
    PostSearch.objects.get(post=other_post, category=sibling_category)

    threads_search.bulk_move_categories_data(
        [default_category, sibling_category], other_category
    )

    ThreadSearch.objects.get(thread=thread, category=other_category)
    PostSearch.objects.get(post=post, category=other_category)

    ThreadSearch.objects.get(thread=other_thread, category=other_category)
    PostSearch.objects.get(post=other_post, category=other_category)


def test_threads_search_delete_category_data_calls_backend(mocker, default_category):
    mock_delete = mocker.patch.object(
        threads_search.backend,
        "delete",
        autospec=True,
        return_value=12,
    )

    assert threads_search.delete_category_data(default_category) == 12
    mock_delete.assert_called_once_with(
        categories=[default_category],
        threads=None,
        posts=None,
        users=None,
    )


def test_threads_search_bulk_delete_categories_data_calls_backend(
    mocker, default_category, sibling_category
):
    mock_delete = mocker.patch.object(
        threads_search.backend,
        "delete",
        autospec=True,
        return_value=12,
    )

    assert (
        threads_search.bulk_delete_categories_data(
            [
                default_category,
                sibling_category,
            ]
        )
        == 12
    )

    mock_delete.assert_called_once_with(
        categories=[
            default_category,
            sibling_category,
        ],
        threads=None,
        posts=None,
        users=None,
    )


def test_threads_search_delete_user_data_calls_backend(mocker, user):
    mock_delete = mocker.patch.object(
        threads_search.backend,
        "delete",
        autospec=True,
        return_value=12,
    )

    assert threads_search.delete_user_data(user) == 12

    mock_delete.assert_called_once_with(
        categories=None,
        threads=None,
        posts=None,
        users=[user],
    )


def test_threads_search_delete_thread_calls_backend(mocker, thread):
    mock_delete = mocker.patch.object(
        threads_search.backend,
        "delete",
        autospec=True,
        return_value=12,
    )

    assert threads_search.delete_thread(thread) == 12

    mock_delete.assert_called_once_with(
        categories=None,
        threads=[thread],
        posts=None,
        users=None,
    )


def test_threads_search_bulk_delete_threads_calls_backend(mocker, thread):
    mock_delete = mocker.patch.object(
        threads_search.backend,
        "delete",
        autospec=True,
        return_value=12,
    )

    assert threads_search.bulk_delete_threads([thread]) == 12

    mock_delete.assert_called_once_with(
        categories=None,
        threads=[thread],
        posts=None,
        users=None,
    )


def test_threads_search_delete_post_calls_backend(mocker, post):
    mock_delete = mocker.patch.object(
        threads_search.backend,
        "delete",
        autospec=True,
        return_value=12,
    )

    assert threads_search.delete_post(post) == 12

    mock_delete.assert_called_once_with(
        categories=None,
        threads=None,
        posts=[post],
        users=None,
    )


def test_threads_search_bulk_delete_posst_calls_backend(mocker, post):
    mock_delete = mocker.patch.object(
        threads_search.backend,
        "delete",
        autospec=True,
        return_value=12,
    )

    assert threads_search.bulk_delete_posts([post]) == 12

    mock_delete.assert_called_once_with(
        categories=None,
        threads=None,
        posts=[post],
        users=None,
    )


def test_threads_search_clear_calls_backend(mocker):
    mock_clear = mocker.patch.object(
        threads_search.backend,
        "clear",
        autospec=True,
        return_value=1,
    )

    assert threads_search.clear() == 1
    mock_clear.assert_called_once_with()
