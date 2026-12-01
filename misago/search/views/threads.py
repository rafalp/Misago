from urllib.parse import urlencode

from django.core.exceptions import PermissionDenied
from django.db.models import QuerySet, prefetch_related_objects
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render
from django.urls import reverse
from django.utils.translation import npgettext, pgettext

from ...permissions.privatethreads import check_private_threads_permission
from ...plugins import extensions
from ...privatethreads.threadtypes import private_thread_type
from ...threads.models import Post, Thread
from ...threads.threadtypes import thread_type
from ..enums import SearchMode, SearchSort
from ..forms import (
    BaseThreadsSearchForm,
    PrivateThreadsSearchForm,
    SearchForm,
    ThreadsSearchForm,
)
from ..logging import log_search
from ..threads import threads_search
from ..throttling import throttle_search
from ..types import ThreadsSearchResult, ThreadsSearchResultItem
from .base import BaseSearchView, QuickSearchView


class BaseThreadsSearchMixin:
    is_search_public: bool

    def get_search_throttling(self) -> int:
        if self.request.user_permissions.bypass_search_throttling:
            return 0

        return throttle_search(self.request)

    def get_search_throttled_message(self, throttled: int) -> dict[str]:
        params = {"seconds": throttled}

        return {
            "auto_refresh": npgettext(
                "search results throttled message",
                "Search results will load automatically in %(seconds)s second.",
                "Search results will load automatically in %(seconds)s seconds.",
                throttled,
            )
            % params,
            "noscript": npgettext(
                "search results throttled message",
                "Wait %(seconds)s second before searching again.",
                "Wait %(seconds)s seconds before searching again.",
                throttled,
            )
            % params,
        }

    def log_search(self, search_query: str):
        if self.request.user.is_authenticated:
            user = self.request.user
        else:
            user = None

        log_search(user, self.request.user_ip, search_query, self.is_search_public)

    def get_posts_queryset(self, post_ids: list[int]) -> QuerySet[Post]:
        return Post.objects.filter(id__in=post_ids)

    def get_search_result_data(
        self, result: ThreadsSearchResultItem, post: Post
    ) -> dict:
        return {
            "id": post.id,
            "poster": post.poster,
            "poster_name": post.poster_name,
            "posted_at": post.posted_at,
            "categories": self.get_search_result_categories(post),
            "thread_title": result.thread_title,
            "post_content": result.post_content,
            "post_url": reverse("misago:post", kwargs={"post_id": post.id}),
        }

    def get_search_result_categories(self, post: Post) -> list[dict] | None:
        return None


class ThreadsSearchMixin(BaseThreadsSearchMixin):
    is_search_public: bool = True

    def get_search_results_title(self, results: ThreadsSearchResult) -> str:
        results_num = len(results)

        if not results_num:
            return pgettext("search threads results title", "No threads found")

        if results.has_more:
            message = npgettext(
                "search threads results title",
                "Found %(results)s+ thread",
                "Found %(results)s+ threads",
                results_num,
            )
        else:
            message = npgettext(
                "search threads results title",
                "Found %(results)s thread",
                "Found %(results)s threads",
                results_num,
            )

        return message % {"results": results_num}

    def get_search_result_categories(self, post: Post) -> list[dict] | None:
        return self.request.categories.get_ancestors(
            post.category_id, include_self=True
        )


class PrivateThreadsSearchMixin(BaseThreadsSearchMixin):
    is_search_public: bool = False

    def check_permission(self):
        super().check_permission()

        check_private_threads_permission(self.request.user_permissions)

    def get_search_results_title(self, results: ThreadsSearchResult) -> str:
        results_num = len(results)

        if not results_num:
            return pgettext(
                "search private threads results title", "No private threads found"
            )

        if results.has_more:
            message = npgettext(
                "search private threads results title",
                "Found %(results)s+ private thread",
                "Found %(results)s+ private threads",
                results_num,
            )
        else:
            message = npgettext(
                "search private threads results title",
                "Found %(results)s private thread",
                "Found %(results)s private threads",
                results_num,
            )

        return message % {"results": results_num}


class BaseThreadsSearchView(BaseSearchView):
    template_name = "misago/search/threads/index.html"
    results_template_name = "misago/search/threads/results.html"

    search_form: ThreadsSearchForm

    def get(self, request: HttpRequest) -> HttpResponse:
        self.check_permission()
        context = self.get_context_data()

        if request.is_htmx:
            template_name = self.results_template_name
        else:
            template_name = self.template_name

        return render(request, template_name, context)

    def check_permission(self):
        super().check_permission()

    def get_context_data(self) -> dict:
        form = self.get_search_form()
        search_throttled = self.get_search_throttling()

        if self.request.is_htmx and search_throttled:
            raise PermissionDenied(
                self.get_search_throttled_message(search_throttled)["noscript"],
            )

        if form.is_valid() and not search_throttled:
            self.log_search(form.cleaned_data["query"])
            search_results = self.get_search_results_data(form)
        else:
            search_results = None

        if self.request.is_htmx:
            # In HTMX return only search results component
            return search_results

        return {
            "page_title": form.name,
            "breadcrumbs": self.get_breadcrumbs(),
            "form": form,
            "search_throttled": search_throttled,
            "search_throttled_message": self.get_search_throttled_message(
                search_throttled
            ),
            "search_results": search_results,
        }

    def get_search_form(self) -> ThreadsSearchForm:
        extended_form_class = extensions.get(self.form_class)
        return extended_form_class(self.request.GET, request=self.request)

    def get_search_throttling(self) -> int:
        raise NotImplementedError()

    def get_search_throttled_message(self, throttled: int) -> dict[str]:
        raise NotImplementedError()

    def log_search(self, search_query: str):
        raise NotImplementedError()

    def get_search_results_data(self, form: BaseThreadsSearchForm) -> dict:
        from_throttle = (
            self.request.is_htmx and self.request.GET.get("throttled") == "true"
        )

        max_offset = self.get_max_search_offset()
        offset = self.get_search_offset(max_offset)

        results = self.search(form, offset)
        post_ids = [result.post_id for result in results]

        posts: dict[int, Post] = {}
        for post in self.get_posts_queryset(post_ids):
            posts[post.id] = post

        prefetch_related_objects(list(posts.values()), "poster")

        results_data = []
        for result in results:
            results_data.append(
                self.get_search_result_data(result, posts[result.post_id])
            )

        if results.has_more and offset < max_offset:
            next_offset = min(offset + len(results), max_offset)
            more_url = self.get_more_url(form, next_offset)
        else:
            more_url = None

        return {
            "template_name": self.results_template_name,
            "title": self.get_search_results_title(results),
            "from_throttle": from_throttle,
            "results": results_data,
            "offset": offset,
            "has_more": bool(more_url),
            "more_url": more_url,
        }

    def search(self, form: ThreadsSearchForm, offset: int) -> ThreadsSearchResult:
        raise NotImplementedError()

    def get_max_search_offset(self) -> int:
        return self.request.settings.search_threads_max_offset

    def get_search_offset(self, max_offset: int) -> int:
        try:
            offset = int(self.request.GET.get("offset", 0))
        except (ValueError, TypeError):
            raise Http404()

        if offset < 0 or offset > max_offset:
            raise Http404()

        return offset

    def get_search_limit(self) -> int:
        return self.request.settings.search_threads_batch_size

    def get_posts_queryset(self, post_ids: list[int]) -> QuerySet[Post]:
        raise NotImplementedError()

    def get_search_results_title(self, results: ThreadsSearchResult) -> str:
        raise NotImplementedError()

    def get_search_result_data(
        self, result: ThreadsSearchResultItem, post: Post
    ) -> dict:
        raise NotImplementedError()

    def get_more_url(self, form: ThreadsSearchForm, offset: int | None = None) -> str:
        cleaned_data = form.cleaned_data

        data = [
            ("query", cleaned_data["query"]),
            ("mode", cleaned_data["mode"]),
            ("sort", cleaned_data["sort"]),
        ]

        # Put categories in URL only if they are selected
        category = cleaned_data.get("category")
        if self.request.GET.getlist("category") and category:
            data += [("category", category.id) for category in category]

        if users := cleaned_data.get("users"):
            data += [("users", ", ".join(user.slug for user in users))]

        if date_from := cleaned_data["date_from"]:
            data.append(("date_from", date_from))

        if date_to := cleaned_data["date_to"]:
            data.append(("date_to", date_to))

        if offset:
            data.append(("offset", offset))

        return f"{self.request.path}?{urlencode(data)}"


class ThreadsSearchView(ThreadsSearchMixin, BaseThreadsSearchView):
    form_class = ThreadsSearchForm

    def search(self, form: ThreadsSearchForm, offset: int) -> ThreadsSearchResult:
        filters = form.get_search_filters()

        return threads_search.search_threads(
            filters["search_query"],
            self.request.user_permissions,
            filters["categories"],
            users=filters["users"],
            after=filters["date_from"],
            before=filters["date_to"],
            mode=SearchMode(filters["mode"]),
            order_by=SearchSort(filters["sort"]),
            offset=offset,
            limit=self.get_search_limit(),
        )


class PrivateThreadsSearchView(PrivateThreadsSearchMixin, BaseThreadsSearchView):
    form_class = PrivateThreadsSearchForm

    def search(
        self, form: PrivateThreadsSearchForm, offset: int
    ) -> ThreadsSearchResult:
        filters = form.get_search_filters()

        return threads_search.search_private_threads(
            filters["search_query"],
            self.request.user_permissions,
            users=filters["users"],
            after=filters["date_from"],
            before=filters["date_to"],
            mode=SearchMode(filters["mode"]),
            order_by=SearchSort(filters["sort"]),
            offset=offset,
            limit=self.get_search_limit(),
        )


class BaseThreadsQuickSearchView(QuickSearchView):
    form_class: SearchForm
    full_search_url: str
    template_name: str = "misago/quick_search/threads.html"

    def search(self, form: SearchForm) -> ThreadsSearchResult | int:
        if search_throttled := self.get_search_throttling():
            return search_throttled

        self.log_search(form.cleaned_data["query"])

        return self.search_threads(form)

    def get_search_throttling(self) -> int:
        raise NotImplementedError()

    def log_search(self, search_query: str):
        raise NotImplementedError()

    def search_threads(self, form: SearchForm) -> ThreadsSearchResult:
        raise NotImplementedError()

    def get_search_limit(self) -> int:
        return self.request.settings.search_threads_quick_max_results

    def get_context_data(
        self, form: ThreadsSearchForm, results: ThreadsSearchResult | int
    ) -> dict:
        if isinstance(results, int):
            return {
                "title": self.get_search_throttled_message(results)["noscript"],
                "query": form.cleaned_data["query"],
                "results": [],
                "search_throttled": results,
                "full_search_url": self.get_full_search_url(),
            }

        post_ids = [result.post_id for result in results]

        posts: dict[int, Post] = {}
        for post in self.get_posts_queryset(post_ids):
            posts[post.id] = post

        prefetch_related_objects(list(posts.values()), "poster")

        return {
            "title": self.get_search_results_title(results),
            "query": form.cleaned_data["query"],
            "results": [
                self.get_search_result_data(result, posts[result.post_id])
                for result in results
                if result.post_id in posts
            ],
            "has_more": bool(results.has_more),
            "full_search_url": self.get_full_search_url(),
        }

    def get_search_throttled_message(self, throttled: int) -> dict[str]:
        raise NotImplementedError()

    def get_posts_queryset(self, post_ids: list[int]) -> QuerySet[Post]:
        raise NotImplementedError()

    def get_search_results_title(self, results: ThreadsSearchResult) -> str:
        raise NotImplementedError()

    def get_search_result_data(
        self, result: ThreadsSearchResultItem, post: Post
    ) -> dict:
        raise NotImplementedError()

    def get_full_search_url(self) -> str:
        return reverse(self.full_search_url)


class ThreadsQuickSearchView(ThreadsSearchMixin, BaseThreadsQuickSearchView):
    form_class = ThreadsSearchForm
    full_search_url = "misago:threads-search"

    def search_threads(self, form: SearchForm) -> ThreadsSearchResult:
        filters = form.get_search_filters()

        return threads_search.search_threads(
            filters["search_query"],
            self.request.user_permissions,
            filters["categories"],
            mode=SearchMode.THREADS,
            order_by=SearchSort.RELEVANCE,
            long_excerpts=False,
            limit=self.get_search_limit(),
        )


class PrivateThreadsQuickSearchView(
    PrivateThreadsSearchMixin, BaseThreadsQuickSearchView
):
    form_class = PrivateThreadsSearchForm
    full_search_url = "misago:private-threads-search"

    def search_threads(self, form: SearchForm) -> ThreadsSearchResult:
        return threads_search.search_private_threads(
            form.cleaned_data["search_query"],
            self.request.user_permissions,
            mode=SearchMode.THREADS,
            order_by=SearchSort.RELEVANCE,
            long_excerpts=False,
            limit=self.get_search_limit(),
        )


class ThreadPostsQuickSearchMixin:
    template_name: str = "misago/quick_search/thread-posts.html"

    def get(self, request: HttpRequest, thread_id: int):
        self.check_permission()

        thread = self.get_thread(thread_id)
        form = self.get_search_form()

        if error := self.get_validation_error(form):
            raise PermissionDenied(error)

        results = self.search(form, thread)
        context_data = self.get_context_data(form, results)

        return render(request, self.template_name, context_data)

    def search(self, form: SearchForm, thread: Thread) -> ThreadsSearchResult:
        if search_throttled := self.get_search_throttling():
            return search_throttled

        self.log_search(form.cleaned_data["query"])

        return self.search_thread_posts(form, thread)

    def get_search_results_title(self, results: ThreadsSearchResult) -> str:
        results_num = len(results)

        if not results_num:
            return pgettext("search thread posts results title", "No posts found")

        if results.has_more:
            message = npgettext(
                "search thread posts results title",
                "Found %(results)s+ post",
                "Found %(results)s+ posts",
                results_num,
            )
        else:
            message = npgettext(
                "search thread posts results title",
                "Found %(results)s post",
                "Found %(results)s posts",
                results_num,
            )

        return message % {"results": results_num}

    def get_full_search_url(self) -> None:
        return None


class ThreadPostsQuickSearchView(
    ThreadPostsQuickSearchMixin, ThreadsSearchMixin, BaseThreadsQuickSearchView
):
    form_class = ThreadsSearchForm

    def get_thread(self, thread_id: int) -> Thread:
        return thread_type.get_thread(self.request, thread_id)

    def search_thread_posts(
        self, form: PrivateThreadsSearchForm, thread: Thread
    ) -> ThreadsSearchResult:
        filters = form.get_search_filters()

        return threads_search.search_threads(
            filters["search_query"],
            self.request.user_permissions,
            filters["categories"],
            threads=[thread],
            mode=SearchMode.POSTS,
            order_by=SearchSort.RELEVANCE,
            long_excerpts=False,
            limit=self.get_search_limit(),
        )


class PrivateThreadPostsQuickSearchView(
    ThreadPostsQuickSearchMixin, PrivateThreadsSearchMixin, BaseThreadsQuickSearchView
):
    form_class = PrivateThreadsSearchForm

    def get_thread(self, thread_id: int) -> Thread:
        return private_thread_type.get_thread(self.request, thread_id)

    def search_thread_posts(
        self, form: PrivateThreadsSearchForm, thread: Thread
    ) -> ThreadsSearchResult:
        return threads_search.search_private_threads(
            form.cleaned_data["search_query"],
            self.request.user_permissions,
            threads=[thread],
            mode=SearchMode.POSTS,
            order_by=SearchSort.RELEVANCE,
            long_excerpts=False,
            limit=self.get_search_limit(),
        )
