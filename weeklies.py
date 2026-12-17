import pandas as pd
import requests

def get_weekly_market_share():
    """
    Returns dataframe of total number of text requests by model authors
    market_share_df
    - date
    - *list of model authors*
    """
    url = "https://openrouter.ai/api/frontend/v1/public/stats/rankings/modality-chart?routeSegment=text"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36",
        "Referer": "https://openrouter.ai/",
        "Accept": "application/json",
    }

    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    records = data["data"]["marketShareData"]

    # Rows = date, columns = company, values = the numbers in each 'ys' dict
    market_share_df = pd.DataFrame(
        [r["ys"] for r in records],
        index=pd.DatetimeIndex([r["x"] for r in records], name="date"),
    ).sort_index()

    # Order companies by total (largest first), keeping 'Others' last
    order = market_share_df.drop(columns="Others", errors="ignore").sum().sort_values(ascending=False).index.tolist()
    if "Others" in market_share_df:
        order.append("Others")
    market_share_df = market_share_df[order].astype("Int64")
    market_share_df = market_share_df.reset_index()
    
    return market_share_df

def get_model_catalog():
    """
    Returns a dataframe with a list of all models on openrouter

    list of columns: ['slug', 'permaslug', 'name', 'short_name', 'author', 'group',
       'description', 'created_at', 'updated_at', 'knowledge_cutoff',
       'context_length', 'input_modalities', 'output_modalities',
       'supports_reasoning', 'model_traits', 'supported_parameters',
       'max_completion_tokens', 'max_prompt_tokens', 'has_endpoint',
       'pricing_strategy', 'price_prompt', 'price_completion',
       'price_cache_read', 'price_cache_write', 'price_cache_write_1h',
       'price_web_search', 'price_internal_reasoning', 'price_request',
       'price_image', 'price_image_token', 'price_image_output', 'price_audio',
       'price_audio_output', 'price_input_audio_cache', 'discount',
       'discount_to_user', 'provider_name', 'provider_slug', 'variant',
       'quantization', 'is_free', 'status', 'deprecation_date', 'headquarters',
       'datacenters', 'trains_on_data', 'retains_prompts']
    """
    url = "https://openrouter.ai/api/frontend/v1/public/catalog/catalog/models"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36",
        "Referer": "https://openrouter.ai/",
        "Accept": "application/json",
    }

    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    def to_float(x):
        try:
            return float(x)
        except (TypeError, ValueError):
            return None


    def join_list(x):
        return ",".join(map(str, x)) if isinstance(x, list) else None


    # Raw pricing keys -> output columns (USD per unit; unit depends on pricing_strategy)
    PRICE_FIELDS = {
        "prompt": "price_prompt",
        "completion": "price_completion",
        "input_cache_read": "price_cache_read",
        "input_cache_write": "price_cache_write",
        "input_cache_write_1h": "price_cache_write_1h",
        "web_search": "price_web_search",
        "internal_reasoning": "price_internal_reasoning",
        "request": "price_request",
        "image": "price_image",
        "image_token": "price_image_token",
        "image_output": "price_image_output",
        "audio": "price_audio",
        "audio_output": "price_audio_output",
        "input_audio_cache": "price_input_audio_cache",
    }


    def flatten(m):
        raw_endpoint = m.get("endpoint")
        e = raw_endpoint or {}
        pi = e.get("provider_info") or {}
        dp = pi.get("dataPolicy") or {}
        pr = e.get("pricing") or {}
        row = {
            # identity / metadata
            "slug": m.get("slug"),
            "permaslug": m.get("permaslug"),
            "name": m.get("name"),
            "short_name": m.get("short_name"),
            "author": m.get("author"),
            "group": m.get("group"),
            "description": m.get("description"),
            "created_at": m.get("created_at"),
            "updated_at": m.get("updated_at"),
            "knowledge_cutoff": m.get("knowledge_cutoff"),
            # capabilities
            "context_length": m.get("context_length"),
            "input_modalities": join_list(m.get("input_modalities")),
            "output_modalities": join_list(m.get("output_modalities")),
            "supports_reasoning": m.get("supports_reasoning"),
            "model_traits": join_list((m.get("features") or {}).get("model_traits")),
            "supported_parameters": join_list(e.get("supported_parameters")),
            "max_completion_tokens": e.get("max_completion_tokens"),
            "max_prompt_tokens": e.get("max_prompt_tokens"),
            # endpoint availability (False = catalog entry with no active provider)
            "has_endpoint": bool(raw_endpoint),
            # pricing
            "pricing_strategy": pi.get("pricingStrategy"),
        }
        for raw_key, col in PRICE_FIELDS.items():
            row[col] = to_float(pr.get(raw_key))
        row.update({
            "discount": to_float(pr.get("discount")),
            "discount_to_user": to_float(e.get("discount_to_user")),
            # provider / endpoint
            "provider_name": e.get("provider_name"),
            "provider_slug": e.get("provider_slug"),
            "variant": e.get("variant"),
            "quantization": e.get("quantization"),
            "is_free": e.get("is_free"),
            "status": e.get("status"),  # 0 = healthy; negative = unhealthy/disabled
            "deprecation_date": e.get("deprecation_date"),
            "headquarters": pi.get("headquarters"),
            "datacenters": join_list(pi.get("datacenters")),
            "trains_on_data": dp.get("training"),
            "retains_prompts": dp.get("retainsPrompts"),
        })
        return row


    df = pd.DataFrame([flatten(m) for m in data["data"]])

    # Types
    for c in ["created_at", "updated_at"]:
        df[c] = pd.to_datetime(df[c], errors="coerce", utc=True)
    for c in ["is_free", "trains_on_data", "retains_prompts"]:
        df[c] = df[c].astype("boolean")
    for c in ["status", "max_completion_tokens", "max_prompt_tokens"]:
        df[c] = df[c].astype("Int64")

    # Sanity checks
    key = ["slug", "provider_slug", "variant"]
    assert not df[df.has_endpoint].duplicated(key).any(), "model/provider/variant is not unique"
    assert not df[~df.has_endpoint].slug.duplicated().any(), "duplicate endpoint-less slugs"

    return df

def get_open_closed_token_share():
    """
    Returns a dataframe which lists the number of tokens processed each week split by open and closed models
    
    open_closed_df
    - date
    - open: total tokens from open models
    - closed: total tokens from closed models
    - open_pct: % of total for open models
    - closed_pct: % of total for closed models
    """

    url = "https://openrouter.ai/api/frontend/v1/public/stats/rankings/open-closed"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36",
        "Referer": "https://openrouter.ai/",
        "Accept": "application/json",
    }

    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    records = data["data"]

    # Columns: date, open, closed (values come from each 'ys' dict)
    open_closed_df = pd.DataFrame(
        [{"date": r["x"], **r["ys"]} for r in records],
        columns=["date", "open", "closed"],
    )
    open_closed_df["date"] = pd.to_datetime(open_closed_df["date"])
    open_closed_df = open_closed_df.sort_values("date", ignore_index=True)

    # Share of each week's total, in percent
    total = open_closed_df["open"] + open_closed_df["closed"]
    open_closed_df["open_pct"] = (open_closed_df["open"] / total * 100).round(2)
    open_closed_df["closed_pct"] = (open_closed_df["closed"] / total * 100).round(2)
    
    return open_closed_df

def get_monthly_session_cost():
    """
    Returns a dataframe that contains the session cost across different harness/model/turn combinations

    session_cost_df:
    - label: name of harness
    - model
    - 1_turn
    - 2-9_turns
    - 10-49_turns
    - 50+_turns
    - window_days: number of days in the window
    - windowEnd
    """

    url = "https://openrouter.ai/api/frontend/v1/public/stats/rankings/session-cost"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36",
        "Referer": "https://openrouter.ai/",
        "Accept": "application/json",
    }

    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    session = data["data"]
    # API bucket name -> column name
    bucket_names = {
        "single": "1_turn",
        "short": "2-9_turns",
        "core": "10-49_turns",
        "long": "50+_turns",
    }

    rows = []
    for h in session["harnesses"]:
        for m in h["models"]:
            # Map each bucket name to its median cost in USD
            costs = {p["bucket"]: p["medianUsd"] for p in m["points"]}
            rows.append(
                {
                    "label": h["label"],
                    "model": m["model"],
                    **{col: costs.get(b) for b, col in bucket_names.items()},  # missing bucket = NaN
                    "windowDays": session["windowDays"],
                    "windowEnd": session["windowEnd"],
                }
            )

    session_cost_df = pd.DataFrame(rows)
    return session_cost_df