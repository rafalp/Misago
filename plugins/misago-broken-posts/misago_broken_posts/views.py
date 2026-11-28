from functools import reduce
from operator import or_

from django.db.models import Q
from django.utils.translation import pgettext_lazy

from misago.admin.views import generic
from misago.threads.models import Post


class BrokenPostsAdmin(generic.AdminBaseMixin):
    root_link = "misago:admin:plugins:brokenposts:index"
    model = Post
    templates_dir = "broken_posts/admin"

    def get_queryset(self):
        qs = super().get_queryset()
        return qs.select_related("thread", "category")


class ListView(BrokenPostsAdmin, generic.ListView):
    items_per_page = 20
    ordering = [
        ("-id", pgettext_lazy("admin broken posts ordering choice", "From newest")),
        ("id", pgettext_lazy("admin broken posts ordering choice", "From oldest")),
    ]

    broken_syntax = (
        "[quote",
        "[code",
        "[url",
        "[img",
        "```",
    )

    def get_queryset(self):
        qs = super().get_queryset()

        q_objects = [
            Q(content_parsed__icontains=syntax) for syntax in self.broken_syntax
        ]

        return qs.filter(reduce(or_, q_objects, Q()))
