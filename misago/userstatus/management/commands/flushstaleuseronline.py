from time import time

from django.core.management.base import BaseCommand

from ....cache.versions import get_cache_versions
from ....conf.dynamicsettings import DynamicSettings
from ...online import flush_stale_user_online


class Command(BaseCommand):
    help = "Flushes stale user online records."

    def handle(self, *args, **options):
        cache_version = get_cache_versions()
        settings = DynamicSettings(cache_version)

        start_time = time()
        deleted = flush_stale_user_online(settings.user_online_delete_older_than)
        total_time = "{:.2f}s".format(time() - start_time)

        if deleted == 1:
            self.stdout.write(f"Deleted one stale online record in {total_time}.")
        else:
            self.stdout.write(
                f"Deleted {deleted} stale online records in {total_time}."
            )
