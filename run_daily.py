"""Runs every function in dailies.py and saves the results (see save_outputs.py)."""
import dailies
from save_outputs import run

JOBS = {
    dailies.get_today_app_rankings: ["app_rankings"],
    dailies.get_today_benchmark_scores: [
        "benchmark_percentiles",
        "benchmark_indexes",
        "avg_cost_per_100_requests",
        "weighted_input_prices",
    ],
    dailies.get_model_task_token_spend: [
        "macro_spend",
        "task_spend",
        "macro_tokens",
        "task_tokens",
    ],
    dailies.get_model_tokens_daily: ["model_tokens"],
    dailies.get_model_performance_daily: ["model_performance"],
    dailies.get_providers_info: ["providers"],
}

if __name__ == "__main__":
    run(JOBS)
