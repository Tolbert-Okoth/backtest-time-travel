# timetravel: is your backtest buying at prices that are already gone?

[![tests](https://github.com/Tolbert-Okoth/backtest-time-travel/actions/workflows/tests.yml/badge.svg)](https://github.com/Tolbert-Okoth/backtest-time-travel/actions/workflows/tests.yml)
![python](https://img.shields.io/badge/python-3.10%E2%80%933.12-blue)
![license](https://img.shields.io/badge/license-MIT-green)
![data](https://img.shields.io/badge/data-synthetic%20only-lightgrey)

A trade hits its target at 10:03, inside the 10:00 bar. The engine looks at the 10:00 bar again, sees the signal is still on, and buys at that bar's **open**: a price from three minutes ago, and a cheaper one.

Every fill is a real price. Every signal uses only past bars. The usual look-ahead checks pass. And the strategy makes money on a random walk.

![time travel](docs/time_travel.png)

## What the demo shows (synthetic data, `python examples/headline.py`)
A driftless random walk, one simple rule (buy at the open, fixed target and stop), costs included.

| Run | Trades | Win rate | Profit factor | Points | Opened in the past |
|---|---|---|---|---|---|
| Engine with the bug | 7,452 | 79.2 % | **1.10** | **+19.8** | 82.5 % |
| Same engine, fixed | 5,519 | 74.2 % | 0.83 | −29.3 | 0 % |

On 20 other random walks without costs, the buggy engine made money on **20 of 20**. The fixed one made money on 9.

## The trap after the trap
The natural next step is to replay the buggy trade list on finer prices. **That does not clean it.** The replay was still profitable on 19 of the same 20 empty markets. The bug picked its entry bars because it already knew something had happened inside them, and the list keeps that knowledge.

Fix the engine and rerun. Do not rescue the list.

## Why I built it
I found this in my own engine. Two of the three best rules from a 20,480-rule search dropped from about +257 to +145 units of risk when I rebuilt them on 1-minute prices. All trades had passed my price checks and my look-ahead checks. What was wrong was the *order* of events. I threw the run away, fixed the engine and added the check in this package.

## Quick start
```bash
pip install "git+https://github.com/Tolbert-Okoth/backtest-time-travel.git#egg=timetravel[plot]"
```
```python
import timetravel as tt

problems = tt.audit_trades(trades, bars)          # one True/False column per problem
print(problems.mean())                            # share of trades affected

bad = tt.truncation_test(my_signal, bars)         # delete the future: does the last signal change?
unsure = tt.same_bar_stop_and_target(bars, trades)   # bars that touched both levels
fine = tt.replay_on_fine_bars(trades, minute_bars, n=5)   # only for a list that passes the audit
```
`trades` needs `entry_bar, entry_when, entry, exit_bar, exit_when, exit, side`, where `*_when` is `"open"`, `"inside"` or `"close"`. The last two checks also need `stop` and `target`.

## What each check catches
| Check | Catches | Misses |
|---|---|---|
| `audit_trades`: price outside the bar | impossible fills | fills at real prices at the wrong time |
| `audit_trades`: reopened in the past | **the bug above** | mistakes in the signal |
| `truncation_test` | signals that use later bars or whole-sample averages | mistakes in the order of fills |
| `same_bar_stop_and_target` | exits a bar cannot decide | |
| `replay_on_fine_bars` | wrong guesses about what came first inside a bar | a list that was made with knowledge of the future |

No single check covers the others. Run them all.

## Limits
- `audit_trades` trusts the `*_when` labels your engine writes. If an engine records an inside-bar exit as `"open"`, the audit cannot see it.
- "Reopened in the past" is for one position at a time. Pass `one_position=False` for engines that hold several.
- `replay_on_fine_bars` handles entries at the open with one fixed stop and target.
- A clean audit means the backtest is possible, not that the strategy is good.

## Data and licensing
This repository contains no market data. All figures come from random numbers. Code: MIT License (see `LICENSE`).

## Disclaimer
Research and educational software. Not investment advice, and no warranty.
