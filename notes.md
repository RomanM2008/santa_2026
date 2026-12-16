# Santa 2026 — notes and observations

## Ratio `value_limit / max(targets)` (scored, 1000 puzzles)

| stat | value |
| --- | --- |
| mean | 2.258 |
| std | 0.963 |
| min | 1.000 |
| 25% | 1.294 |
| 50% | 2.236 |
| 75% | 3.092 |
| max | 5.000 |

**Observations**
- Wide spread, from 1.0 to 5.0: puzzles differ a lot in how tight the limit is.
- The minimum is exactly 1.0: some puzzles have a limit equal to the largest target.
- About 25% of puzzles have a ratio below 1.3 (tight); about half are at 2.2 or above (loose).
- The first 10 rows (1.0 to 3.6) are consistent with the overall distribution.

**Implications for the solver**
- With a ratio below 2, the largest target cannot be produced by division (except `/1`), since that needs `a = t * b <= limit`.
- With a ratio near 1.0, overshooting a target and coming back via subtraction or division is practically unavailable, so chains are almost monotonic.
- With a ratio of 2 or more, values like `2t` and `3t` can be used as intermediates.
- Operand bounds should be built into candidate generation rather than checked afterwards.

## Ratio `value_limit / max(targets)`: practice vs scored

| stat | practice (200) | scored (1000) |
| --- | --- | --- |
| mean | 2.145 | 2.258 |
| std | 1.007 | 0.963 |
| min | 1.000 | 1.000 |
| 25% | 1.124 | 1.294 |
| 50% | 1.999 | 2.236 |
| 75% | 2.996 | 3.092 |
| max | 5.000 | 5.000 |

**Observations**
- The distributions are very similar (same 1 to 5 range, similar spread), so practice is a reasonable proxy for scored.
- Practice is slightly tighter (25%: 1.12 vs 1.29; median: 2.0 vs 2.24), consistent with its larger share of tiny puzzles and different family proportions.
- Practice median and 75% quantile are almost exactly 2.0 and 3.0. This may be a coincidence, or the ratio may be generated around integer levels or tied to `design_tier`. Not verified yet.