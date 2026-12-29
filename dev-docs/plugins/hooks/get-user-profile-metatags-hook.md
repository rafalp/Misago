# `get_user_profile_metatags_hook`

This hook allows plugins to replace or extend the logic used to retrieve user profile metatags.


## Location

This hook can be imported from `misago.profiles.hooks`:

```python
from misago.profiles.hooks import get_user_profile_metatags_hook
```


## Filter

```python
def custom_get_user_profile_metatags_filter(
    action: GetUserProfileMetaTagsHookAction,
    request: HttpRequest,
    user: 'User',
    title: str,
) -> dict[str, MetaTag]:
    ...
```

A function implemented by a plugin that can be registered in this hook.


### Arguments

#### `action: GetUserProfileMetaTagsHookAction`

Next function registered in this hook, either a custom function or Misago's standard one.

See the [action](#action) section for details.


#### `request: HttpRequest`

The request object.


#### `user: User`

The `User` to retrieve profile metatags for.


#### `title: str`

A `str` with current page's title ("About", "Threads", ect.).


### Return value

A `dict[str, MetaTag]` with the user profile metatags.


## Action

```python
def get_user_profile_metatags_action(request: HttpRequest, user: 'User', title: str) -> dict[str, MetaTag]:
    ...
```

Misago function for retrieving user profile metatags.


### Arguments

#### `request: HttpRequest`

The request object.


#### `user: User`

The `User` to retrieve profile metatags for.


#### `title: str`

A `str` with current page's title ("About", "Threads", ect. ect.).


### Return value

A `dict[str, MetaTag]` with the user profile metatags.


## Example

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