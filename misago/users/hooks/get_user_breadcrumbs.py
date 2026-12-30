from typing import TYPE_CHECKING, Protocol

from django.http import HttpRequest

from ...plugins.hooks import FilterHook

if TYPE_CHECKING:
    from ..models import User


class GetUserBreadcrumbsHookAction(Protocol):
    """
    Misago function for retrieving a user's breadcrumbs.

    # Arguments

    ## `request: HttpRequest`

    The request object.

    ## `user: "User"`

    The `User` to retrieve breadcrumbs for.

    ## `include_user: bool = False`

    Include `user` as the last breadcrumb.

    Defaults to `False`.

    # Return value

    A `dict` with a breadcrumbs template component.
    """

    def __call__(
        self,
        request: HttpRequest,
        user: "User",
        include_user: bool = False,
    ) -> dict: ...


class GetUserBreadcrumbsHookFilter(Protocol):
    """
    A function implemented by a plugin that can be registered in this hook.

    # Arguments

    ## `action: GetUserBreadcrumbsHookAction`

    Next function registered in this hook, either a custom function or
    Misago's standard one.

    See the [action](#action) section for details.

    ## `request: HttpRequest`

    The request object.

    ## `user: "User"`

    The `User` to retrieve breadcrumbs for.

    ## `include_user: bool = False`

    Include `user` as the last breadcrumb.

    Defaults to `False`.

    # Return value

    A `dict` with a breadcrumbs template component.
    """

    def __call__(
        self,
        action: GetUserBreadcrumbsHookAction,
        request: HttpRequest,
        user: "User",
        include_user: bool = False,
    ) -> dict: ...


class GetUserBreadcrumbsHook(
    FilterHook[
        GetUserBreadcrumbsHookAction,
        GetUserBreadcrumbsHookFilter,
    ]
):
    """
    This hook allows plugins to replace or extend the logic used to
    retrieve a user's breadcrumbs.

    # Example

    Change the icon used for the user's breadcrumb:

    ```python
    from django.http import HttpRequest
    from misago.users.hooks import get_user_breadcrumbs_hook
    from misago.users.models import User


    @get_user_breadcrumbs_hook.append_filter
    def set_user_breadcrumb_icon(
        action,
        request: HttpRequest,
        user: "User",
        include_user: bool = False,
    ) -> dict:
        breadcrumbs = action(request, user, include_user)
        breadcrumbs[-1]["icon"] = "tabler/user.svg"
        return breadcrumbs
    """

    __slots__ = FilterHook.__slots__

    def __call__(
        self,
        action: GetUserBreadcrumbsHookAction,
        request: HttpRequest,
        user: "User",
        include_user: bool = False,
    ) -> dict:
        return super().__call__(action, request, user, include_user)


get_user_breadcrumbs_hook = GetUserBreadcrumbsHook()
