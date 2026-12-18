from enum import StrEnum

from django.utils.translation import pgettext_lazy


class ShowUserStatus(StrEnum):
    ONLINE_AND_BANS = "online_and_bans"
    BANS = "bans"
    NONE = "none"

    @classmethod
    def get_choices(cls):
        return (
            (
                cls.ONLINE_AND_BANS.value,
                pgettext_lazy("show user status", "Online status and bans"),
            ),
            (
                cls.BANS.value,
                pgettext_lazy("show user status", "Bans only"),
            ),
            (
                cls.NONE.value,
                pgettext_lazy("show user status", "Don't show"),
            ),
        )
