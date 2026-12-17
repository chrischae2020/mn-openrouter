"""Runs every function in weeklies.py and saves the results (see save_outputs.py)."""
import weeklies
from save_outputs import run

JOBS = {
    weeklies.get_weekly_market_share: ["weekly_market_share"],
    weeklies.get_model_catalog: ["model_catalog"],
    weeklies.get_open_closed_token_share: ["open_closed_token_share"],
    weeklies.get_monthly_session_cost: ["session_cost"],
}

if __name__ == "__main__":
    run(JOBS)
