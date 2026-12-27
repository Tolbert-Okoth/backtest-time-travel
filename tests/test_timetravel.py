import unittest

import numpy as np
import pandas as pd

import timetravel as tt


class TestTimeTravel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fine = tt.random_walk(60_000, seed=1); cls.bars = tt.to_coarse(cls.fine, 5); w = np.ones(len(cls.bars), bool)
        cls.bug = tt.run_target_stop(cls.bars, w, 0.0006, 0.0006, time_travel=True); cls.ok = tt.run_target_stop(cls.bars, w, 0.0006, 0.0006)

    def test_coarse_bars(self):
        self.assertEqual(len(self.bars), 12_000); f = self.fine.iloc[5:10]; b = self.bars.iloc[1]
        self.assertEqual((b.open, b.high, b.low, b.close), (f.open.iloc[0], f.high.max(), f.low.min(), f.close.iloc[-1]))

    def test_the_bug_is_caught_and_the_fixed_engine_is_clean(self):
        a, b = tt.audit_trades(self.bug, self.bars), tt.audit_trades(self.ok, self.bars)
        self.assertGreater(a.reopened_in_the_past.mean(), 0.3); self.assertFalse(b.to_numpy().any())
        self.assertFalse(a.drop(columns="reopened_in_the_past").to_numpy().any())   # every single price looks fine

    def test_profit_comes_from_the_bug(self):
        kw = dict(target=0.0004, stop=0.0012); bug, ok = [], []
        for k in range(10):
            b = tt.to_coarse(tt.random_walk(40_000, seed=50 + k), 5); w = np.ones(len(b), bool)
            bug.append(tt.run_target_stop(b, w, time_travel=True, **kw).pnl.sum()); ok.append(tt.run_target_stop(b, w, **kw).pnl.sum())
        self.assertGreaterEqual(sum(x > 0 for x in bug), 9); self.assertLess(abs(np.mean(ok)) / (np.std(ok) / 10 ** 0.5), 3)

    def test_other_problems(self):
        t = self.ok.iloc[:4].copy(); h = self.bars.high.to_numpy()
        t.loc[0, "entry"] = h[t.entry_bar[0]] * 1.01; t.loc[1, "exit_bar"] = t.entry_bar[1] - 1; a = tt.audit_trades(t, self.bars)
        self.assertTrue(a.entry_outside_bar[0] and a.not_at_open_or_close[0] and a.exit_before_entry[1])
        with self.assertRaises(ValueError):
            tt.audit_trades(t.assign(entry_when="noon"), self.bars)

    def test_overlap_allowed_when_asked(self):
        self.assertFalse(tt.audit_trades(self.bug, self.bars, one_position=False).reopened_in_the_past.any())

    def test_truncation(self):
        good = lambda b: b.close.rolling(20).mean().to_numpy(); peek = lambda b: b.close.shift(-1).fillna(0).to_numpy(); norm = lambda b: ((b.close - b.close.mean()) / b.close.std()).to_numpy()
        b = self.bars.iloc[:600]
        self.assertEqual(tt.truncation_test(good, b), []); self.assertEqual(len(tt.truncation_test(peek, b)), 25); self.assertGreater(len(tt.truncation_test(norm, b)), 20)

    def test_replay_and_ambiguous_bars(self):
        r = tt.replay_on_fine_bars(self.ok, self.fine, 5); self.assertGreater(len(r), 0.95 * len(self.ok)); self.assertTrue((r.fine_entry.to_numpy()[1:] > r.fine_exit.to_numpy()[:-1]).all())
        self.assertLess(abs(r.pnl.mean() / r.pnl.std() * np.sqrt(len(r))), 3); m = tt.same_bar_stop_and_target(self.bars, self.ok); self.assertTrue(0 <= m.mean() < 0.2)


if __name__ == "__main__":
    unittest.main()
