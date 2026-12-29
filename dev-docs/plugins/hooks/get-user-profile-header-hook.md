# `get_user_profile_header_hook`

This hook allows plugins to replace or extend the logic used to retrieve user profile header component.


## Location

This hook can be imported from `misago.profiles.hooks`:

```python
from misago.profiles.hooks import get_user_profile_header_hook
```


## Filter

```python
def custom_get_user_profile_header_filter(
    action: GetUserProfileHeaderHookAction,
    request: HttpRequest,
    user: 'User',
) -> dict:
    ...
```

A function implemented by a plugin that can be registered in this hook.


### Arguments

#### `action: GetUserProfileHeaderHookAction`

Next function registered in this hook, either a custom function or Misago's standard one.

See the [action](#action) section for details.


#### `request: HttpRequest`

The request object.


#### `user: User`

The `User` to retrieve profile header for.


### Return value

A `dict` with the user profile header component.


## Action

```python
def get_user_profile_header_action(request: HttpRequest, user: 'User') -> dict:
    ...
```

Misago function for retrieving user profile header component.


### Arguments

#### `request: HttpRequest`

The request object.


#### `user: User`

The `User` to retrieve profile header for.


### Return value

A `dict` with the user profile header component.


## Example

Add new header metadata item to user profiles.

```python
from django.http import HttpRequest
from misago.metadata import NumberMetadata
from misago.users.models import User


@get_user_profile_header_hook.append_filter
def add_user_profile_activity_link(
    action,
    request: HttpRequest,
    user: User,
) -> dict:
    data = action(request, user)

    if views := user.plugin_data.get("views"):
        data["meta"]["items"].append(
            NumberMetadata(
                id="profile-views",
                text="%(number)s views",
                number=view,
                icon="tabler/eye.svg",
            )
        )

    return data