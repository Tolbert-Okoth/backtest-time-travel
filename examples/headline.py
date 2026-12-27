"""Reproduce the README figure and table (synthetic data only). Run: python examples/headline.py  (needs matplotlib)."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import timetravel as tt

OUT = os.path.join(os.path.dirname(__file__), "..", "docs"); os.makedirs(OUT, exist_ok=True)
fine = tt.random_walk(300_000, seed=7); bars = tt.to_coarse(fine, 5); want = np.ones(len(bars), bool); kw = dict(target=0.0004, stop=0.0012, cost=0.004)
bug = tt.run_target_stop(bars, want, time_travel=True, **kw); ok = tt.run_target_stop(bars, want, **kw); rep, res = (tt.replay_on_fine_bars(t, fine, 5, cost=0.004) for t in (ok, bug))
rows = []
for name, t in (("Engine with the bug", bug), ("Same engine, fixed", ok), ("Fixed trades replayed on 1-minute bars", rep), ("Buggy trades replayed on 1-minute bars", res)):
    past = tt.audit_trades(t, bars).reopened_in_the_past.mean() if "entry_bar" in t else np.nan
    w, l = t.pnl[t.pnl > 0].sum(), -t.pnl[t.pnl <= 0].sum(); rows.append((name, len(t), round(100 * (t.pnl > 0).mean(), 1), round(w / l, 2), round(t.pnl.sum(), 1), round(100 * past, 1)))
s = pd.DataFrame(rows, columns=["run", "trades", "win_pct", "profit_factor", "points", "reopened_in_the_past_pct"]); s.to_csv(os.path.join(OUT, "summary.csv"), index=False); print(s.to_string(index=False))
fig, ax = plt.subplots(figsize=(8, 4.2), dpi=130)
for t, lab, col in ((bug, "with the bug", "#c44e52"), (ok, "fixed", "#2a6f97"), (res, "buggy list, replayed on 1-minute bars", "#8c8c8c")):
    x = t.exit_bar.to_numpy() if "exit_bar" in t else t.fine_exit.to_numpy() / 5; y = t.pnl.cumsum().to_numpy(); ax.plot(x, y, color=col, lw=1.8); ax.annotate(lab, (x[-1], y[-1]), xytext=(6, 0), textcoords="offset points", color=col, va="center", fontsize=9)
ax.axhline(0, color="#999", lw=0.8); ax.set_xlim(0, len(bars) * 1.5); ax.set_xlabel("5-minute bar"); ax.set_ylabel("points, after costs"); ax.set_title("A random walk, bought by the same rule", loc="left"); ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "time_travel.png"))
