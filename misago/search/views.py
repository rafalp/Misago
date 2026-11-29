from typing import TYPE_CHECKING, Union
from urllib.parse import urlencode

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db.models import QuerySet, prefetch_related_objects
from django.http import Http404, HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.utils.translation import npgettext, pgettext
from django.views import View

from ..categories.models import Category
from ..categories.proxy import CategoryProxy
from ..metadata import (
    DatetimeMetadata,
    NumberMetadata,
    TextMetadata,
)
from ..permissions.checkutils import check_permissions
from ..permissions.privatethreads import check_private_threads_permission
from ..permissions.search import check_search_permission, check_search_users_permission
from ..plugins import extensions
from ..threads.models import Post
from .categories import get_searchable_category_ids
from .enums import SearchMode, SearchSort
from .forms import (
    BaseThreadsSearchForm,
    PrivateThreadsSearchForm,
    SearchForm,
    ThreadsSearchForm,
    UsersSearchForm,
)
from .logging import log_search
from .threads import threads_search
from .throttling import throttle_search
from .types import ThreadsSearchResult, ThreadsSearchResultItem
from .users import search_users

if TYPE_CHECKING:
    from ..users.models import User


class SearchView(View):
    template_name = "misago/search/index.html"
    header_template_name = "misago/search/header.html"

    def get(self, request: HttpRequest) -> HttpResponse:
        self.check_permission()
        context = self.get_context_data()
        return render(request, self.template_name, context)

    def check_permission(self):
        check_search_permission(self.request.user_permissions)

    def get_context_data(self):
        search_forms = self.get_search_forms()

        return {
            "header": self.get_header_data(),
            "search_forms": search_forms,
        }

    def get_header_data(self) -> dict:
        return {"template_name": self.header_template_name}

    def get_search_forms(self) -> list[SearchForm]:
        forms = []

        if threads_search_form := self.get_threads_search_form():
            forms.append(threads_search_form)

        if private_threads_form := self.get_private_threads_search_form():
            forms.append(private_threads_form)

        if users_form := self.get_users_search_form():
            forms.append(users_form)

        if not forms:
            raise PermissionDenied(
                pgettext(
                    "search permission error",
                    "You can't search this site.",
                )
            )

        return forms

    def get_threads_search_form(self) -> ThreadsSearchForm:
        request = self.request

        searchable_categories = get_searchable_category_ids(
            request.user_permissions, request.categories
        )

        if searchable_categories:
            form_class = extensions.get(ThreadsSearchForm)
            return form_class(request=self.request)

    def get_private_threads_search_form(self) -> PrivateThreadsSearchForm | None:
        with check_permissions():
            check_private_threads_permission(self.request.user_permissions)
            form_class = extensions.get(PrivateThreadsSearchForm)
            return form_class(request=self.request)

    def get_users_search_form(self) -> UsersSearchForm | None:
        with check_permissions():
            check_search_users_permission(self.request.user_permissions)
            form_class = extensions.get(UsersSearchForm)
            return form_class(request=self.request)


class BaseSearchView(View):
    breadcrumbs_template_name = "misago/search/breadcrumbs.html"

    def get_breadcrumbs(self):
        return {
            "id": "breadcrumbs",
            "template_name": self.breadcrumbs_template_name,
        }


# Threads search mixins
# Implement search logic shared between full and quick search views
# Fat base class with thin inheritors


class BaseThreadsSearchMixin:
    is_search_public: bool

    def check_permission(self):
        check_search_permission(self.request.user_permissions)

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
        raise NotImplementedError()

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
            raise ValueError()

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
            categories=filters["categories"],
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


class UsersSearchMixin:
    def get_search_results_title(self, results: list["User"]) -> str:
        results_num = len(results)

        if not results_num:
            return pgettext("search users results title", "No users found")

        return npgettext(
            "search users results title",
            "Found %(results)s user",
            "Found %(results)s users",
            results_num,
        ) % {"results": results_num}

    def search(self, form: UsersSearchForm) -> list["User"]:
        request = self.request

        return search_users(
            request.user_permissions,
            form.cleaned_data["query"],
            request.settings.search_users_max_results,
            request.settings.search_users_max_candidates,
            include_self=True,
        )


class UsersSearchView(UsersSearchMixin, BaseSearchView):
    template_name = "misago/search/users/index.html"
    results_template_name = "misago/search/users/results.html"

    form_class = UsersSearchForm
    is_search_public: bool = True

    def get(self, request: HttpRequest) -> HttpResponse:
        self.check_permission()
        context = self.get_context_data()

        if request.is_htmx:
            template_name = self.results_template_name
        else:
            template_name = self.template_name

        return render(request, template_name, context)

    def check_permission(self):
        user_permissions = self.request.user_permissions

        check_search_permission(user_permissions)
        check_search_users_permission(user_permissions)

    def get_context_data(self) -> dict:
        form = self.get_search_form()

        if form.is_valid():
            search_results = self.get_search_results_data(form)
        else:
            search_results = None

        return {
            "page_title": form.name,
            "breadcrumbs": self.get_breadcrumbs(),
            "form": form,
            "search_results": search_results,
        }

    def get_search_form(self) -> ThreadsSearchForm:
        extended_form_class = extensions.get(self.form_class)
        return extended_form_class(self.request.GET, request=self.request)

    def get_search_results_data(self, form: BaseThreadsSearchForm) -> dict:
        results = self.search(form)

        return {
            "template_name": self.results_template_name,
            "title": self.get_search_results_title(results),
            "results": [self.get_search_result_data(user) for user in results],
        }

    def get_search_result_data(self, user: "User") -> dict:
        group = self.request.groups[user.group_id]

        if user.title:
            title = user.title
        elif group.user_title:
            title = group.translated_user_title()
        else:
            title = None

        return {
            "id": user.id,
            "avatars": user.avatars,
            "username": user.username,
            "title": title,
            "css_suffix": group.css_suffix,
            "group_color": group.color,
            "url": reverse(
                "misago:user", kwargs={"user_id": user.id, "slug": user.slug}
            ),
            "meta": self.get_search_result_meta_data(user),
            "stats": self.get_search_result_stats_data(user),
        }

    def get_search_result_meta_data(self, user: "User") -> dict:
        items = []

        group = self.request.groups[user.group_id]
        if group and group.is_public:
            if group.is_admin:
                icon = "tabler/shield.svg"
            else:
                icon = "tabler/users.svg"

            if group.is_page:
                group_url = reverse("misago:users-rank", kwargs={"slug": group.slug})
            else:
                group_url = None

            items.append(
                TextMetadata(
                    id="user-group",
                    text=str(group.name),
                    icon=icon,
                    url=group_url,
                )
            )

        items.append(
            DatetimeMetadata(
                id="user-registered",
                text="%(datetime)s",
                datetime=user.joined_on,
                icon="tabler/calendar.svg",
            )
        )

        return {
            "template_name": "misago/meta.html",
            "items": items,
        }

    def get_search_result_stats_data(self, user: "User") -> dict:
        items = []

        if user.threads:
            items.append(
                NumberMetadata(
                    id="user-threads",
                    text=npgettext(
                        "user card threads stat",
                        "%(number)s thread",
                        "%(number)s threads",
                        user.threads,
                    ),
                    number=user.threads,
                )
            )

        if user.posts:
            items.append(
                NumberMetadata(
                    id="user-posts",
                    text=npgettext(
                        "user card posts stat",
                        "%(number)s post",
                        "%(number)s posts",
                        user.posts,
                    ),
                    number=user.posts,
                )
            )

        return {
            "template_name": "misago/meta.html",
            "items": items,
        }


class QuickSearchView(View):
    form_class: SearchForm

    def get(self, request: HttpRequest):
        self.check_permissions()

        form = self.get_search_form()

        if error := self.get_validation_error(form):
            raise PermissionDenied(error)

        results = self.search(form)
        context_data = self.get_context_data(form, results)

        return render(request, self.template_name, context_data)

    def check_permissions(self):
        check_search_permission(self.request.user_permissions)

    def get_search_form(self) -> ThreadsSearchForm:
        extended_form_class = extensions.get(self.form_class)
        return extended_form_class(
            {"query": self.request.GET.get("query")}, request=self.request
        )

    def get_validation_error(self, form: SearchForm) -> str | None:
        if form.is_valid():
            return None

        if query_errors := form.errors.get("query"):
            return query_errors[0]

        if form.non_field_errors():
            return form.non_field_errors[0]

        return pgettext("quick search unexpected error", "Unexpected error")

    def search(self, form: SearchForm) -> list:
        raise NotImplementedError()

    def get_context_data(self, form: SearchForm, results: list) -> dict:
        raise NotImplementedError()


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
            categories=filters["categories"],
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


class UsersQuickSearchView(UsersSearchMixin, QuickSearchView):
    form_class = UsersSearchForm
    template_name = "misago/quick_search/users.html"

    def check_permissions(self):
        super().check_permissions()

        check_search_users_permission(self.request.user_permissions)

    def get_context_data(self, form: UsersSearchForm, results: list["User"]) -> dict:
        return {
            "title": self.get_search_results_title(results),
            "query": form.cleaned_data["query"],
            "results": [self.get_search_result_data(user) for user in results],
        }

    def get_search_result_data(self, user: "User") -> dict:
        group = self.request.groups[user.group_id]

        if user.title:
            title = user.title
        elif group.user_title:
            title = group.translated_user_title()
        else:
            title = None

        return {
            "id": user.id,
            "avatars": user.avatars,
            "username": user.username,
            "title": title,
            "css_suffix": group.css_suffix,
            "group_color": group.color,
            "url": reverse(
                "misago:user", kwargs={"user_id": user.id, "slug": user.slug}
            ),
            "meta": self.get_search_result_meta_data(user),
        }

    def get_search_result_meta_data(self, user: "User") -> dict:
        items = []

        group = self.request.groups[user.group_id]
        if group and group.is_public:
            if group.is_admin:
                icon = "tabler/shield.svg"
            else:
                icon = "tabler/users.svg"

            items.append(
                TextMetadata(
                    id="user-group",
                    text=str(group.name),
                    icon=icon,
                )
            )

        if user.posts:
            items.append(
                NumberMetadata(
                    id="user-posts",
                    text=npgettext(
                        "user card posts stat",
                        "%(number)s post",
                        "%(number)s posts",
                        user.posts,
                    ),
                    number=user.posts,
                    icon="tabler/messages.svg",
                )
            )

        items.append(
            DatetimeMetadata(
                id="user-registered",
                text="%(datetime)s",
                datetime=user.joined_on,
                icon="tabler/calendar.svg",
            )
        )

        return {
            "template_name": "misago/meta.html",
            "items": items,
        }


class UsersSuggestView(View):
    EXCLUDES_LIMIT = 50

    def get(self, request):
        if query := self.get_search_query():
            results = self.search_users(query, self.get_excluded_ids())
        else:
            results = []

        return JsonResponse({"results": list(map(self.serialize_result, results))})

    def get_search_query(self) -> str:
        return self.request.GET.get("query", "").strip().lower()

    def get_excluded_ids(self) -> set[int]:
        excluded_ids: set[int] = set()

        for user_id in self.request.GET.getlist("exclude")[: self.EXCLUDES_LIMIT]:
            try:
                excluded_ids.add(int(user_id))
            except (TypeError, ValueError):
                pass
        return excluded_ids

    def search_users(self, query: str, exclude_ids: set[int]) -> list["User"]:
        request = self.request

        return search_users(
            request.user_permissions,
            query,
            request.settings.search_users_max_suggestions,
            request.settings.search_users_max_candidates,
            include_self=True,
            exclude=exclude_ids,
        )

    def serialize_result(self, user: "User") -> dict:
        return {
            "id": user.id,
            "username": user.username,
            "slug": user.slug,
            "avatar": user.avatars,
        }
