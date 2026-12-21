from datetime import timedelta

import pytest

from ..models import UserOnline
from ..tasks import flush_stale_user_online


def test_flushstaleuseronline_command_deletes_old_useronline_record(user, other_user):
    user_online = UserOnline.objects.create(user=user)

    other_user_online = UserOnline.objects.create(user=other_user)
    other_user_online.last_seen_at -= timedelta(days=71)
    other_user_online.save()

    flush_stale_user_online()

    user_online.refresh_from_db()

    with pytest.raises(UserOnline.DoesNotExist):
        other_user_online.refresh_from_db()
