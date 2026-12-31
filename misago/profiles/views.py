from typing import TYPE_CHECKING

from django.contrib.auth import get_user_model
from django.db.models import QuerySet
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views import View

from ..metatags.metatag import MetaTag
from ..permissions.profiles import check_see_profile_permission
from ..users.breadcrumbs import get_user_breadcrumbs
from .header import get_profile_header_data
from .menu import get_profile_menu
from .metatags import get_profile_metatags

if TYPE_CHECKING:
    from ..users.models import User


class ProfileView(View):
    template_name: str

    def get(self, request: HttpRequest, user_id: int, slug: str) -> HttpResponse:
        user = self.get_user(user_id)
        self.check_permission(user)

        if response := self.get_valid_slug_redirect(user, slug):
            return response

        context = self.get_context_data(user)
        return render(request, self.template_name, context)

    def get_user(self, user_id: int) -> "User":
        user_model = get_user_model()

        try:
            queryset = self.get_user_queryset()
            return queryset.get(id=user_id)
        except user_model.DoesNotExist:
            raise Http404()

    def get_user_queryset(self) -> QuerySet:
        queryset = get_user_model().objects

        if (
            not self.request.user.is_authenticated
            or not self.request.user.is_misago_admin
        ):
            queryset = queryset.filter(is_active=True)

        return queryset

    def get_valid_slug_redirect(self, user: "User", slug: str) -> HttpResponse | None:
        if self.request.is_htmx or user.slug == slug:
            return None

        return redirect(
            reverse(
                self.request.resolver_match.view_name,
                kwargs={"user_id": user.id, "slug": user.slug},
            )
        )

    def check_permission(self, user: "User"):
        check_see_profile_permission(self.request.user_permissions, user)

    def get_context_data(self, user: "User") -> dict:
        menu = get_profile_menu(self.request, user)
        title = list(filter(lambda i: i.active, menu["items"]))[0].text

        metatags = self.get_metatags(user, title)

        context = {
            "profile": user,
            "metatags": metatags,
            "meta_description": self.get_metata_description(user, title, metatags),
            "breadcrumbs": self.get_breadcrumbs_data(user, title),
            "header": self.get_header_data(user),
            "menu": menu,
            "title": title,
        }

        return context

    def get_metatags(self, user: "User", title: str) -> dict[str, MetaTag]:
        return get_profile_metatags(self.request, user, title)

    def get_metata_description(
        self, user: "User", title: str, metatags: dict[str, MetaTag]
    ) -> str:
        return metatags["description"].content

    def get_breadcrumbs_data(self, user: "User", title: str) -> dict:
        return get_user_breadcrumbs(self.request, user)

    def get_header_data(self, user: "User") -> dict:
        return get_profile_header_data(self.request, user)


class IndexProfileView(ProfileView):
    def get(self, request: HttpRequest, user_id: int, slug: str) -> HttpResponse:
        user = self.get_user(user_id)
        self.check_permission(user)

        menu_items = get_profile_menu(request, user)["items"]
        return redirect(menu_items[0].url, permanent=True)


class AboutProfileView(ProfileView):
    template_name = "misago/profile/about.html"

    def get_metatags(self, user: "User", title: str) -> dict[str, MetaTag]:
        metatags = super().get_metatags(user, title)
        metatags["type"] = MetaTag(property="og:type", content="profile")
        return metatags


class PostsProfileView(ProfileView):
    template_name = "misago/profile/posts.html"


class ThreadsProfileView(PostsProfileView):
    template_name = "misago/profile/threads.html"


class LikesProfileView(PostsProfileView):
    template_name = "misago/profile/likes.html"


class FollowingProfileView(ProfileView):
    template_name = "misago/profile/following.html"


class FollowersProfileView(FollowingProfileView):
    template_name = "misago/profile/followers.html"
