from typing import TYPE_CHECKING

from django.core.exceptions import PermissionDenied
from django.http import HttpRequest
from django.shortcuts import render
from django.utils.translation import pgettext
from django.views import View

from ...permissions.search import check_search_permission
from ...plugins import extensions
from ..forms import SearchForm, ThreadsSearchForm


class BaseSearchView(View):
    breadcrumbs_template_name = "misago/search/breadcrumbs.html"

    def check_permission(self):
        check_search_permission(self.request.user_permissions)

    def get_breadcrumbs(self):
        return {
            "id": "breadcrumbs",
            "template_name": self.breadcrumbs_template_name,
        }


class QuickSearchView(View):
    form_class: SearchForm

    def get(self, request: HttpRequest):
        self.check_permission()

        form = self.get_search_form()

        if error := self.get_validation_error(form):
            raise PermissionDenied(error)

        results = self.search(form)
        context_data = self.get_context_data(form, results)

        return render(request, self.template_name, context_data)

    def check_permission(self):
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
