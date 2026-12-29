from typing import TYPE_CHECKING, Protocol

from django.http import HttpRequest

from ...metatags.metatag import MetaTag
from ...plugins.hooks import FilterHook

if TYPE_CHECKING:
    from ...users.models import User


class GetUserProfileMetaTagsHookAction(Protocol):
    """
    Misago function for retrieving user profile metatags.

    # Arguments

    ## `request: HttpRequest`

    The request object.

    ## `user: User`

    The `User` to retrieve profile metatags for.

    ## `title: str`

    A `str` with current page's title ("About", "Threads", ect. ect.).

    # Return value

    A `dict[str, MetaTag]` with the user profile metatags.
    """

    def __call__(
        self,
        request: HttpRequest,
        user: "User",
        title: str,
    ) -> dict[str, MetaTag]: ...


class GetUserProfileMetaTagsHookFilter(Protocol):
    """
    A function implemented by a plugin that can be registered in this hook.

    # Arguments

    ## `action: GetUserProfileMetaTagsHookAction`

    Next function registered in this hook, either a custom function or
    Misago's standard one.

    See the [action](#action) section for details.

    ## `request: HttpRequest`

    The request object.

    ## `user: User`

    The `User` to retrieve profile metatags for.

    ## `title: str`

    A `str` with current page's title ("About", "Threads", ect.).

    # Return value

    A `dict[str, MetaTag]` with the user profile metatags.
    """

    def __call__(
        self,
        action: GetUserProfileMetaTagsHookAction,
        request: HttpRequest,
        user: "User",
        title: str,
    ) -> dict[str, MetaTag]: ...


class GetUserProfileMetaTagsHook(
    FilterHook[
        GetUserProfileMetaTagsHookAction,
        GetUserProfileMetaTagsHookFilter,
    ]
):
    """
    This hook allows plugins to replace or extend the logic used to
    retrieve user profile metatags.

    # Example

    Add new metatags item to user profiles.

    ```python
    from django.http import HttpRequest
    from misago.metatags.metatag import MetaTag
    from misago.users.models import User


    @get_user_profile_metatags_hook.append_filter
    def add_user_profile_id_metatag(
        action,
        request: HttpRequest,
        user: User,
        title: str,
    ) -> dict[str, MetaTag]:
        metatags = action(request, user, title)

        metatags["user:id"] = MetaTag(
            property="user:id",
            content=user.id,
        )

        return metatags
    """

    __slots__ = FilterHook.__slots__

    def __call__(
        self,
        action: GetUserProfileMetaTagsHookAction,
        request: HttpRequest,
        user: "User",
        title: str,
    ) -> dict[str, MetaTag]:
        return super().__call__(action, request, user, title)


get_user_profile_metatags_hook = GetUserProfileMetaTagsHook()
