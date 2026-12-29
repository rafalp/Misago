from typing import TYPE_CHECKING, Protocol

from django.http import HttpRequest

from ...plugins.hooks import FilterHook

if TYPE_CHECKING:
    from ...users.models import User


class GetUserProfileMenuHookAction(Protocol):
    """
    Misago function for retrieving user profile menu component.

    # Arguments

    ## `request: HttpRequest`

    The request object.

    ## `user: User`

    The `User` to retrieve profile menu for.

    # Return value

    A `dict` with the user profile menu component.
    """

    def __call__(
        self,
        request: HttpRequest,
        user: "User",
    ) -> dict: ...


class GetUserProfileMenuHookFilter(Protocol):
    """
    A function implemented by a plugin that can be registered in this hook.

    # Arguments

    ## `action: GetUserProfileMenuHookAction`

    Next function registered in this hook, either a custom function or
    Misago's standard one.

    See the [action](#action) section for details.

    ## `request: HttpRequest`

    The request object.

    ## `user: User`

    The `User` to retrieve profile menu for.

    # Return value

    A `dict` with the user profile menu component.
    """

    def __call__(
        self,
        action: GetUserProfileMenuHookAction,
        request: HttpRequest,
        user: "User",
    ) -> dict: ...


class GetUserProfileMenuHook(
    FilterHook[
        GetUserProfileMenuHookAction,
        GetUserProfileMenuHookFilter,
    ]
):
    """
    This hook allows plugins to replace or extend the logic used to
    retrieve user profile menu component.

    # Example

    Add new menu item to user profiles.

    ```python
    from django.http import HttpRequest
    from django.urls import reverse
    from misago.menu.item import MenuItem
    from misago.profiles.hooks import get_user_profile_menu_hook
    from misago.users.models import User


    @get_user_profile_menu_hook.append_filter
    def add_user_profile_activity_link(
        action,
        request: HttpRequest,
        user: User,
    ) -> dict:
        data = action(request, user)

        if request.user_permissions.can_see_users_activity_feeds:
            view_name = "activity-feeds:profile"
            data["items"].append(
                MenuItem(
                    id="activity",
                    text="Activity",
                    url=reverse(view_name),
                    active=request.resolver_match.view_name == view_name,
                )
            )

        return data
    """

    __slots__ = FilterHook.__slots__

    def __call__(
        self,
        action: GetUserProfileMenuHookAction,
        request: HttpRequest,
        user: "User",
    ) -> dict:
        return super().__call__(action, request, user)


get_user_profile_menu_hook = GetUserProfileMenuHook()
