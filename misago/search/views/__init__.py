from django.core.exceptions import PermissionDenied
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils.translation import pgettext
from django.views import View

from ...permissions.checkutils import check_permissions
from ...permissions.privatethreads import check_private_threads_permission
from ...permissions.search import check_search_permission, check_search_users_permission
from ...plugins import extensions
from ..categories import get_searchable_category_ids
from ..forms import (
    PrivateThreadsSearchForm,
    SearchForm,
    ThreadsSearchForm,
    UsersSearchForm,
)
from .threads import (
    PrivateThreadsQuickSearchView,
    PrivateThreadsSearchView,
    ThreadsQuickSearchView,
    ThreadsSearchView,
)
from .users import UsersQuickSearchView, UsersSearchView, UsersSuggestView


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
