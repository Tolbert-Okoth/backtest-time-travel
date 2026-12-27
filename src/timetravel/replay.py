"""Replay trades on finer bars: the only way to learn what really happened inside a coarse bar."""
from __future__ import annotations

import numpy as np
import pandas as pd


def to_coarse(fine: pd.DataFrame, n: int) -> pd.DataFrame:
    """Join every `n` fine bars into one (a trailing incomplete group is dropped)."""
    m = len(fine) // n * n; v = fine[["open", "high", "low", "close"]].to_numpy(float)[:m].reshape(-1, n, 4)
    return pd.DataFrame(dict(open=v[:, 0, 0], high=v[:, :, 1].max(1), low=v[:, :, 2].min(1), close=v[:, -1, 3]), index=fine.index[:m:n])


def replay_on_fine_bars(trades: pd.DataFrame, fine: pd.DataFrame, n: int, cost: float = 0.0) -> pd.DataFrame:
    """Rebuild each entry at the OPEN of its coarse bar on the fine bars, one position at a time, with its own `stop` and `target`.

    Feed it a list that already passes `audit_trades`. A list made with a time-travelling engine chose its entry bars with knowledge of what
    happens inside them, so its replay can stay profitable on a market with nothing in it. Fix the engine and rerun; do not rescue the list.

    Entries that would start before the previous trade really ended are skipped. If one fine bar touches both levels, the stop is taken.
    Returns columns entry, exit, pnl (price units after `cost` per trade), fine_entry, fine_exit."""
    o, h, l, c = (fine[k].to_numpy(float) for k in ("open", "high", "low", "close")); free = -1; rows = []
    for b, side, stop, target in trades[["entry_bar", "side", "stop", "target"]].itertuples(index=False):
        i = int(b) * n
        if i <= free or i >= len(o):
            continue
        e = o[i]; x = c[-1]; j = len(o) - 1
        for k in range(i, len(o)):
            if (l[k] <= stop) if side > 0 else (h[k] >= stop):
                x, j = (min(stop, o[k]) if side > 0 else max(stop, o[k])), k; break
            if (h[k] >= target) if side > 0 else (l[k] <= target):
                x, j = target, k; break
        free = j; rows.append((e, x, side * (x - e) - cost, i, j))
    return pd.DataFrame(rows, columns=["entry", "exit", "pnl", "fine_entry", "fine_exit"])
