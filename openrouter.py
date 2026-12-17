import os
import requests
import pandas as pd
from dotenv import load_dotenv
from datetime import date, timedelta

load_dotenv()
api_key = os.getenv("API_KEY")
yesterday = date.today() - timedelta(days=1)

# ==================================  Daily tokens outputted ============================

def rankings_daily_backfill():
    l = []
    dates = [
        ("2025-01-01", "2025-04-30"),
        ("2025-05-01", "2025-08-31"),
        ("2025-09-01", "2025-12-31"),
        ("2026-01-01", "2026-04-30"),
        ("2026-05-01", "2026-08-31"),
        ("2026-09-01", "2026-12-05"),
    ]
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
    df.to_csv('daily_rankings.csv', index=False)
    return df

def rankings_daily_single():
    resp = requests.get(
            "https://openrouter.ai/api/v1/datasets/rankings-daily",
            headers={"Authorization": f"Bearer {api_key}"},
            params={f"end_date": {yesterday}},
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

    df.to_csv("rankings_daily.csv", mode="a", header=False, index=False)