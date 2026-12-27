from datetime import datetime
from zoneinfo import ZoneInfo

from django.conf import settings
from django.utils import timezone


def platform_tz() -> ZoneInfo:
    return ZoneInfo(settings.PLATFORM_TIME_ZONE)


def local_today():
    return timezone.now().astimezone(platform_tz()).date()


def month_bounds(year: int, month: int) -> tuple[datetime, datetime]:
    start = datetime(year, month, 1, tzinfo=platform_tz())
    end = datetime(year + month // 12, month % 12 + 1, 1, tzinfo=platform_tz())
    return start, end


def recent_months(count: int) -> list[tuple[int, int]]:
    """The last `count` months as (year, month), oldest first, including this one."""
    today = local_today()
    index = today.year * 12 + today.month - 1
    months = (divmod(i, 12) for i in range(index - count + 1, index + 1))
    return [(year, month + 1) for year, month in months]
