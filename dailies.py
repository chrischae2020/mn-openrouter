import pandas as pd
import requests
from datetime import date

def get_today_app_rankings():
    """
    Returns a dataframe of Top App rankings for today, the week, and the month
    
    Columns
    - title: name of app
    - slug: alias
    - total_requests: number of requests
    - total_tokens: total number of tokens
    - timeframe: one of (day, week, month)
    - date: date data was gathered 
    """
    url = "https://openrouter.ai/api/frontend/v1/public/stats/rankings/apps"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36",
        "Referer": "https://openrouter.ai/",
        "Accept": "application/json",
    }

    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    apps_day_df = pd.DataFrame()

    for t in ['day', 'month', 'week']:

        temp_df = pd.DataFrame(
            [
                {
                    "title": r["app"]["title"],
                    "slug": r["app"]["slug"],
                    "total_requests": r["total_requests"],
                    "total_tokens": int(r["total_tokens"]),  # API returns this as a string
                }
                for r in data["data"][t]
            ]
        )
        temp_df['timeframe'] = t
        apps_day_df = pd.concat([apps_day_df, temp_df], ignore_index=True)

    apps_day_df['date'] = date.today()
    return apps_day_df


def get_today_benchmark_scores():
    """
    Returns four dataframes that capture benchmark scores

    benchmarks_aa_df
    - date
    - model
    - artificial_analysis_*_index: percentile score for each model

    indexes_aa_df
    - date
    - index_name
    - permaslug
    - score

    avg_cost_df
    - date
    - model_name
    - avg_cost_per_100_requests

    weighted_input_prices_df
    - date
    - model_name
    - weighted_avg_input_price_per_million_tokens

    """
    url = "https://openrouter.ai/api/frontend/v1/public/stats/rankings/benchmarks"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36",
        "Referer": "https://openrouter.ai/",
        "Accept": "application/json",
    }

    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    percentiles = data["data"]["aaData"]["indexPercentilesBySlug"]

    # Artificial intelligence benchmarks
    benchmarks_aa_df = (
        pd.DataFrame.from_dict(percentiles, orient="index")
        .astype("Int64")
        .rename_axis("model")
        .reset_index()
    )
    benchmarks_aa_df.insert(0, "date", date.today())

    # Other indexes
    indexes = data["data"]["aaData"]["indexes"]

    # One row per index / model
    indexes_aa_df = pd.DataFrame(
        [
            {
                "date": date.today(),
                "index_name": index_name,
                "permaslug": r["permaslug"],
                "score": r["score"],
            }
            for index_name, records in indexes.items()
            for r in records
        ]
    )
    indexes_aa_df.head()

    # average cost per 100 requests
    avg_cost_per_100_requests = data["data"]["costPerRequest"]
    avg_cost_df = pd.DataFrame(
        avg_cost_per_100_requests.items(),
        columns=["model_name", "avg_cost_per_100_requests"],
    )
    avg_cost_df.insert(0, "date", date.today())

    # Weighted average input price per 1M tokens
    weighted_input_prices = data["data"]["weightedInputPrices"]
    weighted_input_prices_df = pd.DataFrame(
        weighted_input_prices.items(),
        columns=["model_name", "weighted_avg_input_price_per_million_tokens"],
    )
    weighted_input_prices_df.insert(0, "date", date.today())

    return benchmarks_aa_df, indexes_aa_df, avg_cost_df, weighted_input_prices_df

def get_model_task_token_spend():
    """
    Returns four dataframes on the top models by task with regards to share of tokens and spending
    macro_spend_df
    - key: topic/task
    - label: same as key
    - spendShare: share of spend
    - date

    task_spend_df
    - tag: macro subcategory
    - macroCategory: task type
    - spendShareOfTotal: macro share of spend
    - model 
    - share: model's share for the tag
    - date

    macro_spend_df
    - key: topic/task
    - label: same as key
    - tokenShare: share of tokens
    - date

    task_tokens_df
    - tag: macro subcategory
    - macroCategory: task type
    - tokenShareOfTotal: macro share of tokens
    - model 
    - share: model's share for the tag
    - date
    """
    url = "https://openrouter.ai/api/frontend/v1/public/stats/rankings/task-spend"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36",
        "Referer": "https://openrouter.ai/",
        "Accept": "application/json",
    }

    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    # Share of total spend across different task types
    macro_spend_df = pd.DataFrame(
        data["data"]["spend"]["macroCategories"],
        columns=["key", "label", "spendShare"],
    ).sort_values("spendShare", ascending=False, ignore_index=True)
    macro_spend_df['date'] = date.today()

    # Spend across models for different task types
    task_spend_df = pd.DataFrame(
        [
            {
                "tag": task["tag"],
                "macroCategory": task["macroCategory"],
                "spendShareOfTotal": task["spendShareOfTotal"],
                "model": m["model"],
                "share": m["share"],
            }
            for task in data["data"]["spend"]["tasks"]
            for m in task["models"]
        ]
    )
    task_spend_df["date"] = date.today()

    # Share of total tokens across different task types
    macro_tokens_df = pd.DataFrame(
        data["data"]["tokens"]["macroCategories"],
        columns=["key", "label", "spendShare"],  # API reuses the name "spendShare" for tokens
    ).rename(columns={"spendShare": "tokenShare"}).sort_values("tokenShare", ascending=False, ignore_index=True)
    macro_tokens_df['date'] = date.today()
    
    # Tokens across models for different task types
    task_tokens_df = pd.DataFrame(
        [
            {
                "tag": task["tag"],
                "macroCategory": task["macroCategory"],
                "tokenShareOfTotal": task["spendShareOfTotal"],
                "model": m["model"],
                "share": m["share"],
            }
            for task in data["data"]["tokens"]["tasks"]
            for m in task["models"]
        ]
    )
    task_tokens_df["date"] = date.today()
    
    return macro_spend_df, task_spend_df, macro_tokens_df, task_tokens_df

def get_model_tokens_daily():
    """
    Returns a dataframe calculating the number of tokens processed and outputed by a model today
    list of columns
    ['date', 'model_permaslug', 'variant', 'total_completion_tokens',
       'total_prompt_tokens', 'total_native_tokens_reasoning', 'count',
       'num_media_prompt', 'num_media_completion', 'image_output_requests',
       'num_video_prompt', 'video_output_seconds', 'rerank_documents',
       'stt_transcript_characters', 'realtime_billed_duration_ms',
       'num_audio_prompt', 'total_native_tokens_cached', 'total_tool_calls',
       'requests_with_tool_call_errors', 'total_byok_prompt_tokens',
       'total_byok_completion_tokens', 'variant_permaslug', 'change',
       'rankingMetricValue', 'isSignificantByok']
    """
    url = "https://openrouter.ai/api/frontend/v1/public/stats/rankings/models?view=day"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36",
        "Referer": "https://openrouter.ai/",
        "Accept": "application/json",
    }

    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    df = pd.DataFrame(data['data'])
    return df

def get_model_performance_daily():
    """
    Returns a dataframe that contains performance metrics across models and providers
    
    performance_df:
    ['date', 'id', 'slug', 'name', 'author', 'request_count', 'p50_latency',
       'p50_throughput', 'best_latency_provider', 'best_latency_price',
       'best_throughput_provider', 'best_throughput_price', 'provider_count']
    """

    url = "https://openrouter.ai/api/frontend/v1/public/stats/rankings/performance"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36",
        "Referer": "https://openrouter.ai/",
        "Accept": "application/json",
    }

    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    performance_df = pd.DataFrame(data["data"])
    performance_df.insert(0, "date", date.today())
    
    return performance_df

def get_providers_info():
    """
    Returns a dataframe with a list of providers and some token/input/output metrics

    providers_df
    ['name', 'headquarters', 'modelCount', 'freeModelCount', 'regions',
       'dailyTokens', 'monthlyTokens', 'inputs_text', 'inputs_image',
       'inputs_audio', 'inputs_video', 'inputs_file', 'outputs_text',
       'outputs_image', 'outputs_audio', 'outputs_embeddings', 'date']
    """
    url = "https://openrouter.ai/api/frontend/v1/public/catalog/providers-listing"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36",
        "Referer": "https://openrouter.ai/",
        "Accept": "application/json",
    }

    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    columns = [
        "name",
        "headquarters",
        "modelCount",
        "freeModelCount",
        "regions",
        "dailyTokens",
        "monthlyTokens",
    ]

    providers = data["data"]["providers"]

    # Expand each nested dict into its own set of prefixed columns
    inputs_df = pd.DataFrame([p.get("inputs") or {} for p in providers]).add_prefix("inputs_")
    outputs_df = pd.DataFrame([p.get("outputs") or {} for p in providers]).add_prefix("outputs_")

    providers_df = pd.concat(
        [pd.DataFrame(providers).reindex(columns=columns), inputs_df, outputs_df],
        axis=1,
    )
    providers_df['date'] = date.today()
    return providers_df
