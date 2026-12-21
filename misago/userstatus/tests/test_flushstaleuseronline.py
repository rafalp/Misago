from datetime import timedelta
from io import StringIO

import pytest
from django.core import management

from ..management.commands import flushstaleuseronline
from ..models import UserOnline


def call_command(*args):
    command = flushstaleuseronline.Command()
    stdout = StringIO()

    management.call_command(command, *args, stdout=stdout)

    return [l.strip() for l in stdout.getvalue().strip().splitlines()][0]


def test_flushstaleuseronline_command_deletes_old_useronline_record(user, other_user):
    user_online = UserOnline.objects.create(user=user)

    other_user_online = UserOnline.objects.create(user=other_user)
    other_user_online.last_seen_at -= timedelta(days=71)
    other_user_online.save()

    stdout = call_command()

    assert stdout == "Deleted one stale online record in 0.00s."

    user_online.refresh_from_db()

    with pytest.raises(UserOnline.DoesNotExist):
        other_user_online.refresh_from_db()
