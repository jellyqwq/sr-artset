"""数据过滤工具 - 每天04:00采样的数据"""

from __future__ import annotations

from datetime import datetime, timedelta

import pandas as pd


def daily_sample(csv_path: str = "data/merged.csv", start_date: datetime | None = None) -> pd.DataFrame:
    """每天04:00采样的数据"""
    df = pd.read_csv(csv_path)
    df['datetime'] = pd.to_datetime(df['timestamp'], unit='s').dt.tz_localize('UTC').dt.tz_convert('Asia/Shanghai')

    if start_date is None:
        start_date = datetime(2024, 4, 10)
    end_date = df['datetime'].max()

    cutoff_times = [
        datetime.combine(start_date.date() + timedelta(days=i), datetime.min.time()) + timedelta(hours=4)
        for i in range((end_date.date() - start_date.date()).days + 1)
    ]

    rows = []
    for cutoff in cutoff_times:
        sub = df[df['datetime'] < cutoff]
        if not sub.empty:
            rows.append(sub.iloc[-1])

    return pd.DataFrame(rows)


if __name__ == "__main__":
    print(daily_sample())