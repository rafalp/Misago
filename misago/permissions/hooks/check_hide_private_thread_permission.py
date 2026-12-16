from typing import TYPE_CHECKING, Protocol

from ...categories.models import Category
from ...plugins.hooks import FilterHook
from ...threads.models import Thread

if TYPE_CHECKING:
    from ..proxy import UserPermissionsProxy


class CheckHidePrivateThreadPermissionHookAction(Protocol):
    """
    Misago function used to check if the user has permission to
    hide a private thread. It raises Django's `PermissionDenied` with an
    error message if they can't hide it.

    # Arguments

    ## `permissions: UserPermissionsProxy`

    A proxy object with the current user's permissions.

    ## `thread: Thread`

    A thread to check permissions for.
    """

    def __call__(
        self,
        permissions: "UserPermissionsProxy",
        thread: Thread,
    ) -> None: ...


class CheckHidePrivateThreadPermissionHookFilter(Protocol):
    """
    A function implemented by a plugin that can be registered in this hook.

    # Arguments

    ## `action: CheckHidePrivateThreadPermissionHookAction`

    Next function registered in this hook, either a custom function or
    Misago's standard one.

    See the [action](#action) section for details.

    ## `permissions: UserPermissionsProxy`

    A proxy object with the current user's permissions.

    ## `thread: Thread`

    A thread to check permissions for.
    """

    def __call__(
        self,
        action: CheckHidePrivateThreadPermissionHookAction,
        permissions: "UserPermissionsProxy",
        thread: Thread,
    ) -> None: ...


class CheckHidePrivateThreadPermissionHook(
    FilterHook[
        CheckHidePrivateThreadPermissionHookAction,
        CheckHidePrivateThreadPermissionHookFilter,
    ]
):
    """
    This hook wraps a Misago function used to check if a user has permission to
    hide a private thread. It raises Django's `PermissionDenied` with an error
    message if they don't.

    # Example

    The code below implements a custom filter function that prevents a user from
    hiding a thread if it's title contains a special prefix.

    ```python
    from django.core.exceptions import PermissionDenied
    from misago.permissions.hooks import check_hide_private_thread_permission_hook
    from misago.permissions.proxy import UserPermissionsProxy
    from misago.threads.models import Thread

    @check_hide_private_thread_permission_hook.append_filter
    def check_user_can_hide_thread(
        action,
        permissions: UserPermissionsProxy,
        thread: Thread,
    ) -> None:
        action(permissions, thread)

        if (
            thread.title.startswith("[MVP]")
            and not permissions.is_private_threads_moderator
        ):
            raise PermissionError("Only a moderator can hide this thread.")
    ```
    """

    __slots__ = FilterHook.__slots__

    def __call__(
        self,
        action: CheckHidePrivateThreadPermissionHookAction,
        permissions: "UserPermissionsProxy",
        thread: Thread,
    ) -> None:
        return super().__call__(action, permissions, thread)


check_hide_private_thread_permission_hook = CheckHidePrivateThreadPermissionHook()
