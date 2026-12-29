# `get_user_profile_menu_hook`

This hook allows plugins to replace or extend the logic used to retrieve user profile menu component.


## Location

This hook can be imported from `misago.profiles.hooks`:

```python
from misago.profiles.hooks import get_user_profile_menu_hook
```


## Filter

```python
def custom_get_user_profile_menu_filter(
    action: GetUserProfileMenuHookAction,
    request: HttpRequest,
    user: 'User',
) -> dict:
    ...
```

A function implemented by a plugin that can be registered in this hook.


### Arguments

#### `action: GetUserProfileMenuHookAction`

Next function registered in this hook, either a custom function or Misago's standard one.

See the [action](#action) section for details.


#### `request: HttpRequest`

The request object.


#### `user: User`

The `User` to retrieve profile menu for.


### Return value

A `dict` with the user profile menu component.


## Action

```python
def get_user_profile_menu_action(request: HttpRequest, user: 'User') -> dict:
    ...
```

Misago function for retrieving user profile menu component.


### Arguments

#### `request: HttpRequest`

The request object.


#### `user: User`

The `User` to retrieve profile menu for.


### Return value

A `dict` with the user profile menu component.


## Example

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