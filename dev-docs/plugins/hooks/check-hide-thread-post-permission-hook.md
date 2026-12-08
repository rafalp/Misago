# `check_hide_thread_post_permission_hook`

This hook wraps a Misago function used to check if a user has permission to hide a post in a thread. It raises Django's `PermissionDenied` with an error message if they don't.


## Location

This hook can be imported from `misago.permissions.hooks`:

```python
from misago.permissions.hooks import check_hide_thread_post_permission_hook
```


## Filter

```python
def custom_check_hide_thread_post_permission_filter(
    action: CheckHideThreadPostPermissionHookAction,
    permissions: 'UserPermissionsProxy',
    post: Post,
) -> None:
    ...
```

A function implemented by a plugin that can be registered in this hook.


### Arguments

#### `action: CheckHideThreadPostPermissionHookAction`

Next function registered in this hook, either a custom function or Misago's standard one.

See the [action](#action) section for details.


#### `permissions: UserPermissionsProxy`

A proxy object with the current user's permissions.


#### `post: Post`

A post to check permissions for.


## Action

```python
def check_hide_thread_post_permission_action(permissions: 'UserPermissionsProxy', post: Post) -> None:
    ...
```

Misago function used to check if the user has permission to hide a post in a thread. It raises Django's `PermissionDenied` with an error message if they don't.


### Arguments

#### `permissions: UserPermissionsProxy`

A proxy object with the current user's permissions.


#### `post: Post`

A post to check permissions for.


## Example

The code below implements a custom filter function that prevents a user from hiding a post if it contains a special string.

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