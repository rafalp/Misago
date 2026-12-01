from typing import TYPE_CHECKING

from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.utils.translation import npgettext, pgettext
from django.views import View

from ...metadata import (
    DatetimeMetadata,
    NumberMetadata,
    TextMetadata,
)
from ...permissions.search import check_search_permission, check_search_users_permission
from ...plugins import extensions
from ..forms import UsersSearchForm
from ..users import search_users
from .base import BaseSearchView, QuickSearchView

if TYPE_CHECKING:
    from ...users.models import User


class UsersSearchMixin:
    def check_permission(self):
        super().check_permission()

        check_search_users_permission(self.request.user_permissions)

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

    def get_search_form(self) -> UsersSearchForm:
        extended_form_class = extensions.get(self.form_class)
        return extended_form_class(self.request.GET, request=self.request)

    def get_search_results_data(self, form: UsersSearchForm) -> dict:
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


class UsersQuickSearchView(UsersSearchMixin, QuickSearchView):
    form_class = UsersSearchForm
    template_name = "misago/quick_search/users.html"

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

    def get(self, request: HttpRequest):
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
