"""Checks on a finished trade list and on a signal function.

A trade list is a DataFrame with one row per trade, in the order the engine made them:
    entry_bar, exit_bar   integer positions in the bar table
    entry_when, exit_when "open", "inside" or "close": the moment within that bar
    entry, exit           prices
    side                  +1 or -1
"""
from __future__ import annotations

from typing import Callable, Iterable

import numpy as np
import pandas as pd

WHEN = {"open": 0, "inside": 1, "close": 2}


def audit_trades(trades: pd.DataFrame, bars: pd.DataFrame, one_position: bool = True, tol: float = 1e-9) -> pd.DataFrame:
    """Return one boolean column per problem, same index as `trades`. A clean list has no True anywhere.

    entry_outside_bar / exit_outside_bar   the price was never traded in that bar
    not_at_open_or_close                   the trade claims the open or close but uses another price
    exit_before_entry                      the exit moment lies before the entry moment
    reopened_in_the_past                   (one position at a time) the entry moment lies before the previous exit moment.
                                           The classic case: a trade closes INSIDE a bar and the next one is filled at that bar's OPEN."""
    t = trades; o, h, l, c = (bars[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    eb, xb = t["entry_bar"].to_numpy(int), t["exit_bar"].to_numpy(int)
    ew, xw = t["entry_when"].map(WHEN).to_numpy(), t["exit_when"].map(WHEN).to_numpy(); ep, xp = t["entry"].to_numpy(float), t["exit"].to_numpy(float)
    if pd.isna(ew).any() or pd.isna(xw).any():
        raise ValueError("entry_when and exit_when must be 'open', 'inside' or 'close'")
    outside = lambda b, p: (p > h[b] * (1 + tol)) | (p < l[b] * (1 - tol))
    wrong = lambda b, w, p: ((w == 0) & (np.abs(p / o[b] - 1) > tol)) | ((w == 2) & (np.abs(p / c[b] - 1) > tol))
    start, end = eb * 3 + ew, xb * 3 + xw; past = np.zeros(len(t), bool)
    if one_position and len(t) > 1:
        past[1:] = start[1:] < np.maximum.accumulate(end)[:-1]
    return pd.DataFrame(dict(entry_outside_bar=outside(eb, ep), exit_outside_bar=outside(xb, xp), not_at_open_or_close=wrong(eb, ew, ep) | wrong(xb, xw, xp),
                             exit_before_entry=end < start, reopened_in_the_past=past), index=t.index)


def same_bar_stop_and_target(bars: pd.DataFrame, trades: pd.DataFrame) -> pd.Series:
    """True where the exit bar touched both the `stop` and the `target` column: the bar alone cannot say which came first."""
    b = trades["exit_bar"].to_numpy(int); h, l = bars["high"].to_numpy(float)[b], bars["low"].to_numpy(float)[b]
    s, g = trades["stop"].to_numpy(float), trades["target"].to_numpy(float)
    return pd.Series((np.maximum(s, g) <= h) & (np.minimum(s, g) >= l), index=trades.index)


def truncation_test(signal: Callable[[pd.DataFrame], Iterable[float]], bars: pd.DataFrame, n_cuts: int = 25, min_bars: int = 100, seed: int = 0) -> list[int]:
    """Delete the future and recompute: does the last signal change? Returns the bar positions where it did (empty = no look-ahead found)."""
    full = np.asarray(signal(bars), float); g = np.random.default_rng(seed); bad = []
    if len(full) != len(bars):
        raise ValueError("signal must return one value per bar")
    for k in np.sort(g.choice(np.arange(min_bars, len(bars)), min(n_cuts, len(bars) - min_bars), replace=False)):
        last = np.asarray(signal(bars.iloc[: k + 1]), float)[-1]
        if not np.isclose(last, full[k], rtol=1e-9, atol=1e-12, equal_nan=True):
            bad.append(int(k))
    return bad
