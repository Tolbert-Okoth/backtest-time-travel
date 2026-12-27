"""A tiny engine with the mistake switched on or off, and a market with nothing in it."""
from __future__ import annotations

import numpy as np
import pandas as pd


def random_walk(n: int = 200_000, vol: float = 1e-4, seed: int = 0, sub: int = 10) -> pd.DataFrame:
    """Driftless fine bars built from `sub` smaller steps each. There is nothing to find in this market."""
    x = np.cumsum(np.random.default_rng(seed).normal(0, vol / np.sqrt(sub), n * sub)).reshape(n, sub); prev = np.r_[0.0, x[:-1, -1]]
    p = lambda v: 100 * np.exp(v)
    return pd.DataFrame(dict(open=p(prev), high=p(np.maximum(prev, x.max(1))), low=p(np.minimum(prev, x.min(1))), close=p(x[:, -1])),
                        index=pd.date_range("2024-01-01", periods=n, freq="min"))


def run_target_stop(bars: pd.DataFrame, want: np.ndarray, target: float, stop: float, cost: float = 0.0, time_travel: bool = False) -> pd.DataFrame:
    """Buy at a bar's open while `want` is True (decided on the previous bar), leave at a fixed target or stop (fractions of price).

    time_travel=True contains the bug this package is about: after an exit INSIDE bar t the engine looks at bar t again and buys at its open,
    a price that is already gone. time_travel=False waits for the next bar. If a bar touches both levels, the stop is taken."""
    o, h, l, c = (bars[k].to_numpy(float) for k in ("open", "high", "low", "close")); n = len(o); t = 1; rows = []
    while t < n:
        if not want[t - 1]:
            t += 1; continue
        e = o[t]; s, g = e * (1 - stop), e * (1 + target); x, j, w = c[-1], n - 1, "close"
        for k in range(t, n):
            if l[k] <= s:
                x, j = min(s, o[k]), k; w = "open" if o[k] <= s else "inside"; break
            if h[k] >= g:
                x, j = max(g, o[k]), k; w = "open" if o[k] >= g else "inside"; break
        rows.append((t, "open", e, j, w, x, 1, s, g, x - e - cost))
        t = j if time_travel and j > t else j + 1
    return pd.DataFrame(rows, columns=["entry_bar", "entry_when", "entry", "exit_bar", "exit_when", "exit", "side", "stop", "target", "pnl"])
