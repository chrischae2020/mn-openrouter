import os
import requests
import pandas as pd
from dotenv import load_dotenv
from datetime import date, timedelta
from pathlib import Path

load_dotenv()
api_key = os.getenv("API_KEY")
yesterday = date.today() - timedelta(days=1)
RANKINGS_FILE = Path(__file__).parent / "outputs" / "daily_rankings.csv"

# ==================================  Daily tokens outputted ============================

def get_date_ranges(start=date(2025, 1, 1), end=yesterday, months=4):
    """Returns (start, end) date strings in 4 month increments, with the last one ending yesterday"""
    starts = pd.date_range(start, end, freq=pd.DateOffset(months=months))
    ends = [s - timedelta(days=1) for s in starts[1:]] + [end]
    return [(f"{s:%Y-%m-%d}", f"{e:%Y-%m-%d}") for s, e in zip(starts, ends)]

def rankings_daily_backfill():
    l = []
    dates = get_date_ranges()
    for s, e in dates:
        resp = requests.get(
            "https://openrouter.ai/api/v1/datasets/rankings-daily",
            headers={"Authorization": f"Bearer {api_key}"},
            params={f"start_date": {s}, f"end_date": {e}},
            timeout=30,
        )
        resp.raise_for_status()
        payload = resp.json()

        l = l + payload['data']

    df = pd.DataFrame(l)

    # Slug format is "company/model:variant", where ":variant" is optional
    parts = df["model_permaslug"].str.extract(
        r"^(?:(?P<company>[^/]+)/)?(?P<model>[^:]+)(?::(?P<variant>.+))?$"
    )
    parts["company"] = parts["company"].fillna(parts["model"])  
    parts["variant"] = parts["variant"].fillna("standard")

    df["date"] = pd.to_datetime(df["date"])
    df["total_tokens_bn"] = df["total_tokens"].astype("int64") / 1e9

    df = pd.concat(
        [df[["date"]], parts, df[["total_tokens_bn"]]],
        axis=1,
    )
    df.to_csv(RANKINGS_FILE, index=False)
    return df

def rankings_daily_single():
    """Adds yesterday to daily_rankings.csv, plus any days missed since the last date in the file"""
    last_date = pd.read_csv(RANKINGS_FILE, usecols=["date"])["date"].max()
    start = date.fromisoformat(last_date) + timedelta(days=1)
    if start > yesterday:
        print(f"Already up to date through {last_date}")
        return

    resp = requests.get(
            "https://openrouter.ai/api/v1/datasets/rankings-daily",
            headers={"Authorization": f"Bearer {api_key}"},
            params={"start_date": {start}, "end_date": {yesterday}},
            timeout=30,
        )
    resp.raise_for_status()
    payload = resp.json()
    df = pd.DataFrame(payload['data'])
    # Slug format is "company/model:variant", where ":variant" is optional
    parts = df["model_permaslug"].str.extract(
        r"^(?:(?P<company>[^/]+)/)?(?P<model>[^:]+)(?::(?P<variant>.+))?$"
    )
    parts["company"] = parts["company"].fillna(parts["model"])  
    parts["variant"] = parts["variant"].fillna("standard")

    df["date"] = pd.to_datetime(df["date"])
    df["total_tokens_bn"] = df["total_tokens"].astype("int64") / 1e9

    df = pd.concat(
        [df[["date"]], parts, df[["total_tokens_bn"]]],
        axis=1,
    )

    df.to_csv(RANKINGS_FILE, mode="a", header=False, index=False)
