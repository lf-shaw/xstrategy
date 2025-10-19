from datetime import datetime, timezone


def utc_now(with_tz=False) -> datetime:
    """获取当前的 utc 时间

    Parameters
    ----------
    with_tz : bool, optional
        是否带时区, by default False

    Returns
    -------
    datetime
        当前时间
    """
    now = datetime.now(timezone.utc)
    if with_tz:
        return now
    else:
        return now.replace(tzinfo=None)
