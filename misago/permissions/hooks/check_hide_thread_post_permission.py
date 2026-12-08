from typing import TYPE_CHECKING, Protocol

from ...plugins.hooks import FilterHook
from ...threads.models import Post

if TYPE_CHECKING:
    from ..proxy import UserPermissionsProxy


class CheckHideThreadPostPermissionHookAction(Protocol):
    """
    Misago function used to check if the user has permission to
    hide a post in a thread. It raises Django's `PermissionDenied` with an
    error message if they don't.

    # Arguments

    ## `permissions: UserPermissionsProxy`

    A proxy object with the current user's permissions.

    ## `post: Post`

    A post to check permissions for.
    """

    def __call__(
        self,
        permissions: "UserPermissionsProxy",
        post: Post,
    ) -> None: ...


class CheckHideThreadPostPermissionHookFilter(Protocol):
    """
    A function implemented by a plugin that can be registered in this hook.

    # Arguments

    ## `action: CheckHideThreadPostPermissionHookAction`

    Next function registered in this hook, either a custom function or
    Misago's standard one.

    See the [action](#action) section for details.

    ## `permissions: UserPermissionsProxy`

    A proxy object with the current user's permissions.

    ## `post: Post`

    A post to check permissions for.
    """

    def __call__(
        self,
        action: CheckHideThreadPostPermissionHookAction,
        permissions: "UserPermissionsProxy",
        post: Post,
    ) -> None: ...


class CheckHideThreadPostPermissionHook(
    FilterHook[
        CheckHideThreadPostPermissionHookAction,
        CheckHideThreadPostPermissionHookFilter,
    ]
):
    """
    This hook wraps a Misago function used to check if a user has permission to
    hide a post in a thread. It raises Django's `PermissionDenied` with an error
    message if they don't.

    # Example

    The code below implements a custom filter function that prevents a user from
    hiding a post if it contains a special string.

    ```python
    from django.core.exceptions import PermissionDenied
    from misago.permissions.hooks import check_hide_thread_post_permission_hook
    from misago.permissions.proxy import UserPermissionsProxy
    from misago.threads.models import Post

    @check_hide_thread_post_permission_hook.append_filter
    def check_user_can_hide_thread_post(
        action,
        permissions: UserPermissionsProxy,
        post: Post,
    ) -> None:
        action(permissions, post)

        if (
            "[PROTECT]" in post.content
            and not (
                permissions.is_global_moderator
                or permissions.is_category_moderator(thread.category_id)
            )
        ):
            raise PermissionError("Only a moderator can hide this post.")
    ```
    """

    __slots__ = FilterHook.__slots__

    def __call__(
        self,
        action: CheckHideThreadPostPermissionHookAction,
        permissions: "UserPermissionsProxy",
        post: Post,
    ) -> None:
        return super().__call__(action, permissions, post)


check_hide_thread_post_permission_hook = CheckHideThreadPostPermissionHook()
