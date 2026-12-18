from typing import TYPE_CHECKING, Optional

from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.http import HttpRequest

if TYPE_CHECKING:
    from ..users.models import User
else:
    User = get_user_model()


class MisagoBackend(ModelBackend):
    GET_USER_SELECT_RELATED = ("rank", "online_tracker", "ban_cache")

    def authenticate(
        self, request: HttpRequest, username: str = None, password: str = None, **kwargs
    ) -> Optional["User"]:
        if kwargs.get("email"):
            username = kwargs["email"]  # Bias to email if it was passed explictly

        if not username or not password:
            # If no username or password was given, skip rest of this auth
            # This may happen if we are during different auth flow (eg. OAuth/JWT)
            return None

        try:
            user = User.objects.get_by_username_or_email(username)
        except User.DoesNotExist:
            # Run the default password hasher once to reduce the timing
            # difference between an existing and a non-existing user (#20760).
            User().set_password(password)
        else:
            if user.check_password(password) and self.user_can_authenticate(user):
                return user

    def get_user(self, user_id: int) -> Optional["User"]:
        try:
            user = User._default_manager.select_related(
                *self.GET_USER_SELECT_RELATED
            ).get(id=user_id)
        except User.DoesNotExist:
            return None
        return user if self.user_can_authenticate(user) else None
