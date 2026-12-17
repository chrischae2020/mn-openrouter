"""
Shared by run_daily.py and run_weekly.py: runs functions that return dataframes and saves each
dataframe to outputs/<dataset>/<YYYY-MM-DD>.csv. Re-running on the same day overwrites that day's files.
"""
import sys
import time
from datetime import date
from pathlib import Path

OUTPUT_DIR = Path(__file__).parent / "outputs"
ATTEMPTS = 4
WAIT_SECONDS = 20


def fetch(func, names):
    """Call func, retrying on errors and on empty results (the API sometimes returns no rows)."""
    for attempt in range(1, ATTEMPTS + 1):
        try:
            result = func()
            dfs = result if isinstance(result, tuple) else (result,)
            named = dict(zip(names, dfs, strict=True))
            empty = [name for name, df in named.items() if df.empty]
            if empty:
                raise ValueError(f"no rows returned for {empty}")
            return named
        except Exception as e:
            print(f"{func.__name__}: attempt {attempt}/{ATTEMPTS} failed: {e!r}")
            if attempt == ATTEMPTS:
                raise
            time.sleep(WAIT_SECONDS)


def run(jobs):
    """jobs: {function: [dataset name for each dataframe it returns, in order]}"""
    today = date.today().isoformat()
    failed = []

    for func, names in jobs.items():
        try:
            named = fetch(func, names)
        except Exception:
            failed.append(func.__name__)
            continue  # one broken endpoint shouldn't lose the others

        for name, df in named.items():
            path = OUTPUT_DIR / name / f"{today}.csv"
            path.parent.mkdir(parents=True, exist_ok=True)
            df.to_csv(path, index=False)
            print(f"saved {path.relative_to(OUTPUT_DIR.parent)} ({len(df)} rows)")

    if failed:
        sys.exit(f"Failed: {', '.join(failed)}")
