from typing import TYPE_CHECKING, Protocol

from ...plugins.hooks import FilterHook

if TYPE_CHECKING:
    from ...users.models import User
    from ..proxy import UserPermissionsProxy


class CanSeeUserStatusHookAction(Protocol):
    """
    Misago function used to check if a user can see another user's status.
    Returns `True` if they can and `False` if they don't.

    # Arguments

    ## `permissions: UserPermissionsProxy`

    A proxy object with the current user's permissions.

    ## `user: User`

    The user whose status is being viewed.

    # Return value

    A `bool` with `True` if user can see user's status, and `False` if they can't.
    """

    def __call__(
        self,
        permissions: "UserPermissionsProxy",
        user: "User",
    ) -> bool: ...


class CanSeeUserStatusHookFilter(Protocol):
    """
    A function implemented by a plugin that can be registered in this hook.

    # Arguments

    ## `action: CanSeeUserStatusHookAction`

    Next function registered in this hook, either a custom function or
    Misago's standard one.

    See the [action](#action) section for details.

    # Arguments

    ## `permissions: UserPermissionsProxy`

    A proxy object with the current user's permissions.

    ## `user: User`

    The user whose status is being viewed.

    # Return value

    A `bool` with `True` if user can see user's status, and `False` if they can't.
    """

    def __call__(
        self,
        action: CanSeeUserStatusHookAction,
        permissions: "UserPermissionsProxy",
        user: "User",
    ) -> bool: ...


class CanSeeUserStatusHook(
    FilterHook[
        CanSeeUserStatusHookAction,
        CanSeeUserStatusHookFilter,
    ]
):
    """
    This hook wraps a Misago function used to check if a user can see other user's
    status. Returns `True` if they can and `False` if they don't.

    # Example

    Block a user from seeing another user's status if they are an admin:

    ```python
    from misago.permissions.hooks import can_see_user_status_hook
    from misago.permissions.proxy import UserPermissionsProxy
    from misago.users.models import User

    @can_see_user_status_hook.append_filter
    def hide_misago_admin_status(
        action, permissions: UserPermissionsProxy, user: User
    ) -> bool:
        if (
            user.is_misago_admin
            and (
                permissions.user.is_anonymous
                or not permissions.user.is_misago_admin
            )
        ):
            return False

        return action(permissions, user)
    ```
    """

    __slots__ = FilterHook.__slots__

    def __call__(
        self,
        action: CanSeeUserStatusHookAction,
        permissions: "UserPermissionsProxy",
        user: "User",
    ) -> bool:
        return super().__call__(action, permissions, user)


can_see_user_status_hook = CanSeeUserStatusHook()
