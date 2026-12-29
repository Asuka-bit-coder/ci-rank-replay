# CI Rank Replay

**Can a test scheduler accidentally learn the result of a test it has yet to run?**

Suppose a test passed yesterday, fails this morning and runs again five minutes later. The retry’s history may already contain this morning’s failure. That information is useful for a live scheduler. A scheduler that orders the entire build before it starts would never have seen it.

This offline experiment ranks the same test executions twice. It uses either the history stored on each row or the first history recorded for that test in the cycle. The latter approximates what was available at the start.

## Run the comparison

Python 3.9+ with the standard library. No network or training step is required.

```sh
python3 replay.py
python3 replay.py --budget 25
python3 -m unittest -v
```

Each run checks **288 score and rank pairs** against [the reference table](data/expected.csv) before printing the selected budget. That covers eight projects, three budgets, two history policies and six rules.

## The same tests, a different winner

At a budget of half the rows in each cycle, the top rule changed on both industrial logs. The percentages below are expected shares of all failing executions selected. Higher is better.

| Project | Rule | Stored history | Frozen history |
| --- | --- | ---: | ---: |
| IOF/ROL | Rate4 | **59.02%** | 61.17% |
| IOF/ROL | Decay4 | 57.96% | **62.06%** |
| Paint Control | Rate4 | 61.13% | **60.66%** |
| Paint Control | Decay4 | **61.17%** | 60.29% |

On IOF/ROL, both rules improved. Decay4 improved more, moving from second place to first. On Paint Control the original lead was just 0.04 percentage points. The six Apache Commons projects had no repeated test names within a cycle and served as negative controls.

## How the replay works

- **Score.** Rand ties every row. Last uses the newest outcome. Rate2 and Rate4 average up to two or four recent outcomes. Decay4 uses weights 8, 4, 2, 1 from newest to oldest, normalized over the available history. Streak4 counts consecutive failures from the most recent result. Empty histories receive 0.5 for all five history rules.
- **Select.** Take 25%, 50% or 75% of each cycle by row count, rounding down. If two slots remain in a group of three tied tests with one failure, the expected contribution is 2/3 of a hit. [The implementation](replay.py) uses exact fractions.
- **Compare.** Sum expected hits across cycles and divide by the project’s total failing rows. Equal scores share a rank. The verifier checks exact ranks and accepts a difference of at most 0.00000001 percentage points against the recorded decimals.

## Data and limits

[Grouped counts](data/counts.csv) represent 97,141 execution rows from [eight pinned inputs](inputs.json) in the [tp_rl dataset](https://github.com/moji1/tp_rl/tree/6a392a752a125a69ffd9613f32b93ca65fe11c33/data). Each row groups one cycle by the stored and frozen windows. The prefix `x` preserves leading zeros. A 1 means failure. The final columns give the group size and number of failed executions. See the [ABB source notice](DATA_LICENSE.txt).

The replay starts from grouped counts. It cannot reconstruct test identities, check the original row order or decide which retries were known in advance. It keeps every execution and assumes feedback from a complete cycle. Different weighting can change the conclusion, especially for Paint Control. The six rules are independent baselines. This experiment makes no claim about the ranking of published reinforcement learning models.

The replay and tests were developed with AI assistance.
