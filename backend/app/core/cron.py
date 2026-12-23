from datetime import datetime, timezone

from croniter import croniter


def compute_next_run(
    cron_expr: str,
    base_time: datetime | None = None,
) -> datetime:
    now = base_time or datetime.now(timezone.utc)
    next_dt = croniter(cron_expr, now).get_next(datetime)
    if next_dt.tzinfo is None:
        next_dt = next_dt.replace(tzinfo=timezone.utc)
    return next_dt