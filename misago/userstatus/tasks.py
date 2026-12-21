from logging import getLogger

from celery import shared_task

from ..conf.shortcuts import get_dynamic_settings
from .online import flush_stale_user_online as flush_stale_user_online_impl

logger = getLogger("misago.userstatus")


@shared_task()
def flush_stale_user_online():
    settings = get_dynamic_settings()
    deleted = flush_stale_user_online_impl(settings.user_online_delete_older_than)
    logger.info("Deleted stale user online records: %s", deleted)
