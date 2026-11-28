from django.urls import path
from django.utils.translation import pgettext_lazy

from .views import ListView


class MisagoAdminExtension:
    def register_navigation_nodes(self, site):
        site.add_node(
            name=pgettext_lazy("admin node", "Broken posts"),
            icon="fa fas-spell-checking",
            parent="plugins",
            namespace="brokenposts",
        )

    def register_urlpatterns(self, urlpatterns):
        urlpatterns.namespace("broken-posts/", "brokenposts", "plugins")
        urlpatterns.patterns(
            "plugins:brokenposts",
            path("", ListView.as_view(), name="index"),
            path("<int:page>/", ListView.as_view(), name="index"),
        )
