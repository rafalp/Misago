from ...core.shortcuts import paginate, pagination_dict
from ..serializers import UserCardSerializer


class RankUsers:
    def __init__(self, request, rank, page=0):
        queryset = rank.user_set.select_related("rank", "ban_cache").order_by("slug")

        if not request.user.is_misago_admin:
            queryset = queryset.filter(is_active=True)

        list_page = paginate(
            queryset,
            page,
            request.settings.users_per_page,
            request.settings.users_per_page_orphans,
        )

        self.users = list_page.object_list
        self.paginator = pagination_dict(list_page)

    def get_frontend_context(self):
        context = {"results": UserCardSerializer(self.users, many=True).data}
        context.update(self.paginator)
        return context

    def get_template_context(self):
        return {"users": self.users, "paginator": self.paginator}
