"""timetravel: catch backtests that trade at prices already in the past."""
from .audit import audit_trades, same_bar_stop_and_target, truncation_test
from .demo import random_walk, run_target_stop
from .replay import replay_on_fine_bars, to_coarse

__all__ = ["audit_trades", "same_bar_stop_and_target", "truncation_test", "replay_on_fine_bars", "to_coarse", "random_walk", "run_target_stop"]
__version__ = "0.1.0"
