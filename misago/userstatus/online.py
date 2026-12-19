from datetime import timedelta
from typing import TYPE_CHECKING

from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import UserOnline

if TYPE_CHECKING:
    from ..users.models import User


def get_or_create_user_online(user: "User") -> tuple[UserOnline, bool]:
    try:
        return user.online, False
    except UserOnline.DoesNotExist:
        pass

    now = timezone.now()

    try:
        with transaction.atomic():
            user_online = UserOnline.objects.create(
                user=user,
                last_seen_at=now,
            )
            created = True
    except IntegrityError:
        user_online = UserOnline.objects.get(user=user)
        created = False

    user.online = user_online
    return user_online, created


def update_user_online(user_online: UserOnline, interval: int = 0) -> bool:
    now = timezone.now()

    if interval and user_online.last_seen_at > now - timedelta(seconds=interval):
        return False

    user_online.last_seen_at = now
    user_online.save(update_fields=["last_seen_at"])
    return True
