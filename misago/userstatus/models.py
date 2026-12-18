from django.conf import settings
from django.db import models
from django.utils import timezone


class UserOnline(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        primary_key=True,
        related_name="online_status",
        on_delete=models.CASCADE,
    )
    last_seen_at = models.DateTimeField(default=timezone.now, db_index=True)
