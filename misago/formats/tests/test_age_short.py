from datetime import timedelta

from django.utils import timezone
from freezegun import freeze_time

from ..dates import age_short


def test_age_short_formats_recent_date():
    assert age_short(timezone.now()) == "now"


def test_age_short_formats_date_seconds_ago():
    assert age_short(timezone.now() - timedelta(seconds=17)) == "17s"


def test_age_short_formats_date_minute_ago():
    assert age_short(timezone.now() - timedelta(seconds=50)) == "1m"


def test_age_short_formats_date_minutes_ago():
    assert age_short(timezone.now() - timedelta(seconds=813)) == "14m"


def test_age_short_formats_date_hour_ago():
    assert age_short(timezone.now() - timedelta(seconds=3000)) == "1h"


def test_age_short_formats_date_hours_ago():
    assert age_short(timezone.now() - timedelta(seconds=7000)) == "2h"


def test_age_short_formats_date_day_ago():
    assert age_short(timezone.now() - timedelta(seconds=22 * 3600)) == "1d"


def test_age_short_formats_date_days_ago():
    assert age_short(timezone.now() - timedelta(seconds=2 * 24 * 3600)) == "2d"


def test_age_short_formats_date_year_ago():
    assert age_short(timezone.now() - timedelta(days=300)) == "1y"


def test_age_short_formats_date_years_ago():
    assert age_short(timezone.now() - timedelta(days=800)) == "2y"


@freeze_time("2026-1-5 15:12")
def test_age_short_formats_date_year_ago_off_by_year_but():
    assert age_short(timezone.now().replace(year=2024, month=12, day=21)) == "1y"
