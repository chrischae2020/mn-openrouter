"""
Combines everything in outputs/ into one Excel file, with one tab per dataset
and a metadata tab at the end that explains them.

Run with: python openrouter.py
"""
from pathlib import Path

import pandas as pd
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.hyperlink import Hyperlink

OUTPUT_DIR = Path(__file__).parent / "outputs"
EXCEL_FILE = Path(__file__).parent / "openrouter_history.xlsx"

# Every file already holds the past 52 weeks, so keep one row per week, from the newest file
ROLLING = {"weekly_market_share", "open_closed_token_share"}

# These files don't include the date they were gathered, so it's added from the file name
ADD_SNAPSHOT_DATE = {"model_catalog", "model_tokens", "session_cost"}

DATE_COLUMNS = [
    "snapshot_date",
    "date",
    "windowEnd",
    "created_at",
    "updated_at",
    "knowledge_cutoff",
    "deprecation_date",
]

# Text for the metadata tab. dataset: (what it shows, what one row is, how often it's gathered, notes)
DESCRIPTIONS = {
    "app_rankings": (
        "Top apps using OpenRouter, with their total requests and tokens.",
        "One app, per timeframe, per date",
        "Daily",
        "Each date has three lists, marked in the timeframe column: day, week and month. Filter to one before adding up. Identify apps by title, because some have no slug.",
    ),
    "avg_cost_per_100_requests": (
        "Average cost of 100 requests to each model.",
        "One model, per date",
        "Daily",
        "",
    ),
    "benchmark_indexes": (
        "Benchmark scores for each model, from Artificial Analysis.",
        "One model, per benchmark index, per date",
        "Daily",
        "Scores are only comparable within the same index_name. coding_agent_index can list a model several times with different scores, and the saved data doesn't say what sets them apart.",
    ),
    "benchmark_percentiles": (
        "How each model ranks against the others on each Artificial Analysis benchmark, as a percentile.",
        "One model, per date",
        "Daily",
        "One column per benchmark. Blank means no percentile was given. Some models appear under both a dated and an undated name.",
    ),
    "daily_rankings": (
        "Tokens processed per day by the top models on OpenRouter.",
        "One model and variant, per date",
        "Daily",
        "total_tokens_bn is in billions. The 'other' row combines the models not listed that day. OpenRouter has no data for 2025-06-15 and 2025-07-15.",
    ),
    "macro_spend": (
        "Share of total spend by broad type of task, such as software or data.",
        "One task category, per date",
        "Daily",
        "Shares are fractions: 0.25 means 25%.",
    ),
    "macro_tokens": (
        "Share of total tokens by broad type of task, such as software or data.",
        "One task category, per date",
        "Daily",
        "Shares are fractions: 0.25 means 25%.",
    ),
    "model_catalog": (
        "Every model listed on OpenRouter, with its features, limits, prices and provider.",
        "One model and variant, per snapshot date",
        "Weekly",
        "A model can have several variants, such as standard and batch. Prices are in USD per unit, such as per token. has_endpoint = FALSE means no active provider, so price and provider columns are blank.",
    ),
    "model_performance": (
        "Speed of each model, and which providers are fastest for it.",
        "One model, per date",
        "Daily",
        "p50 means the median. The API doesn't state units; latency looks like milliseconds and throughput like tokens per second.",
    ),
    "model_tokens": (
        "Tokens, requests and other usage for each model over roughly the past 24 hours.",
        "One model and variant, per snapshot date",
        "Daily",
        "Use snapshot_date for trends. The date column is an hourly timestamp from the API that varies by row.",
    ),
    "open_closed_token_share": (
        "Tokens processed each week by open models compared with closed models.",
        "One week",
        "Weekly",
        "date is the Monday the week starts. The last row is usually an incomplete week. open_pct and closed_pct are percentages out of 100.",
    ),
    "providers": (
        "Companies that serve models on OpenRouter, with their headquarters, model counts and token volumes.",
        "One provider, per date",
        "Daily",
        "The inputs_ and outputs_ columns count models that support each type, such as text or image. They can be higher than modelCount, so don't divide one by the other.",
    ),
    "session_cost": (
        "Median cost in USD of a session, by app, model and number of turns in the session.",
        "One app (label) and model, per snapshot date",
        "Weekly",
        "Covers the windowDays days up to windowEnd, so weekly snapshots overlap. Blank means no figure was given.",
    ),
    "task_spend": (
        "Which models people spend the most on for each specific task.",
        "One model, per task (tag), per date",
        "Daily",
        "spendShareOfTotal is the task's share of all spend and repeats for every model in the task. share is the model's share within the task. Both are fractions. Only the top 10 models are listed, so share doesn't add up to 1.",
    ),
    "task_tokens": (
        "Which models process the most tokens for each specific task.",
        "One model, per task (tag), per date",
        "Daily",
        "tokenShareOfTotal is the task's share of all tokens and repeats for every model in the task. share is the model's share within the task. Both are fractions. Only the top 10 models are listed, so share doesn't add up to 1.",
    ),
    "weekly_market_share": (
        "Number of text requests each week, by the company that made the model.",
        "One week, with one column per company",
        "Weekly",
        "date is the Monday the week starts. The last row is usually an incomplete week. Values are counts, not percentages. Blank doesn't mean zero: the company is probably counted in Others that week.",
    ),
    "weighted_input_prices": (
        "Weighted average price of input tokens for each model, per million tokens.",
        "One model, per date",
        "Daily",
        "",
    ),
}


def read_csv(path):
    # Only treat blanks as missing, so text such as "NA" (Namibia) is kept
    return pd.read_csv(path, keep_default_na=False, na_values=[""], low_memory=False)


def load_history(path):
    """Returns the full history of one dataset: a single csv, or a folder of <YYYY-MM-DD>.csv files"""
    if path.is_file():
        df = read_csv(path)
    else:
        dfs = []
        for file in sorted(path.glob("*.csv")):
            day = read_csv(file)
            if path.name in ADD_SNAPSHOT_DATE:
                day.insert(0, "snapshot_date", file.stem)
            dfs.append(day)
        df = pd.concat(dfs, ignore_index=True)

    if path.name in ROLLING:
        df = df.drop_duplicates("date", keep="last").sort_values("date", ignore_index=True)

    for col in df.columns.intersection(DATE_COLUMNS):
        # Excel can't store time zones, so times are saved as UTC
        times = pd.to_datetime(df[col], utc=True, format="ISO8601").dt.tz_localize(None)
        has_time = (times.dropna() != times.dropna().dt.normalize()).any()
        df[col] = times if has_time else times.dt.date

    # Excel files can't contain control characters
    for col in df.select_dtypes("object"):
        df[col] = df[col].map(lambda x: ILLEGAL_CHARACTERS_RE.sub("", x) if isinstance(x, str) else x)

    return df


def describe(name, tab, df):
    """Returns one row of the metadata tab"""
    if name not in DESCRIPTIONS:
        print(f"{name} has no entry in DESCRIPTIONS, so its description will be blank")
    description, one_row_is, gathered, notes = DESCRIPTIONS.get(name, ("", "", "", ""))
    date_col = next((c for c in ("snapshot_date", "date") if c in df), None)
    return {
        "tab": tab,
        "description": description,
        "one_row_is": one_row_is,
        "gathered": gathered,
        "first_date": df[date_col].min() if date_col else None,
        "last_date": df[date_col].max() if date_col else None,
        "rows": len(df),
        "notes": notes,
    }


def create_excel(excel_file=EXCEL_FILE):
    """Writes the full history of every dataset in outputs/ to one Excel file, one tab per dataset, then a metadata tab"""
    paths = sorted(p for p in OUTPUT_DIR.iterdir() if p.suffix == ".csv" or any(p.glob("*.csv")))
    metadata = []

    with pd.ExcelWriter(
        excel_file, engine="openpyxl", date_format="yyyy-mm-dd", datetime_format="yyyy-mm-dd hh:mm:ss"
    ) as writer:
        for path in paths:
            df = load_history(path)
            tab = path.stem[:31]  # Excel's limit for tab names
            df.to_excel(writer, sheet_name=tab, index=False)

            sheet = writer.sheets[tab]
            sheet.freeze_panes = "A2"
            sheet.auto_filter.ref = sheet.dimensions
            for i, col in enumerate(df.columns, start=1):
                sheet.column_dimensions[get_column_letter(i)].width = min(max(len(str(col)) + 4, 14), 40)

            # Keep text that starts with "=" as text instead of letting Excel run it as a formula
            for row in sheet.iter_rows(min_row=2):
                for cell in row:
                    if cell.data_type == "f":
                        cell.data_type = "s"

            metadata.append(describe(path.stem, tab, df))
            print(f"{tab}: {len(df):,} rows")

        pd.DataFrame(metadata).to_excel(writer, sheet_name="metadata", index=False)
        sheet = writer.sheets["metadata"]
        sheet.freeze_panes = "B2"
        for letter, width in zip("ABCDEFGH", [28, 55, 32, 11, 13, 13, 10, 75]):
            sheet.column_dimensions[letter].width = width
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
            link = Hyperlink(ref=row[0].coordinate, location=f"'{row[0].value}'!A1")
            row[0].hyperlink = link  # click a tab name to jump to it
            row[0].style = "Hyperlink"
            row[0].alignment = Alignment(vertical="top")

    print(f"Saved {excel_file}")


if __name__ == "__main__":
    create_excel()
