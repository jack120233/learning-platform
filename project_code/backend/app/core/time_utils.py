from datetime import datetime, timezone


def as_utc(value: datetime) -> datetime:
    """SQLite 的无时区时间按 UTC 读取，PostgreSQL 的带时区时间换算为 UTC。"""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
