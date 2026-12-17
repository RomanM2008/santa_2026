# Santa 2026 — notes and observations

## Ratio `value_limit / max(targets)` (scored, 1000 puzzles)

| stat | value |
|------|-------|
| mean | 2.258 |
| std  | 0.963 |
| min  | 1.000 |
| 25%  | 1.294 |
| 50%  | 2.236 |
| 75%  | 3.092 |
| max  | 5.000 |

**Observations**
- Widespread, from 1.0 to 5.0: puzzles differ a lot in how tight the limit is.
- The minimum is exactly 1.0: some puzzles have a limit equal to the largest target.
- About 25% of puzzles have a ratio below 1.3 (tight); about half are at 2.2 or above (loose).
- The first 10 rows (1.0 to 3.6) are consistent with the overall distribution.

**Implications for the solver**
- With a ratio below 2, the largest target cannot be produced by division (except `/1`), since that needs `a = t * b <= limit`.
- With a ratio near 1.0, overshooting a target and coming back via subtraction or division is practically unavailable, so chains are almost monotonic.
- With a ratio of 2 or more, values like `2t` and `3t` can be used as intermediates.
- Operand bounds should be built into candidate generation rather than checked afterward.

## Ratio `value_limit / max(targets)`: practice vs scored

| stat | practice (200) | scored (1000) |
|------|----------------|---------------|
| mean | 2.145          | 2.258         |
| std  | 1.007          | 0.963         |
| min  | 1.000          | 1.000         |
| 25%  | 1.124          | 1.294         |
| 50%  | 1.999          | 2.236         |
| 75%  | 2.996          | 3.092         |
| max  | 5.000          | 5.000         |

**Observations**
- The distributions are very similar (same 1 to 5 range, similar spread), so practice is a reasonable proxy for scored.
- Practice is slightly tighter (25%: 1.12 vs 1.29; median: 2.0 vs 2.24), consistent with its larger share of tiny puzzles and different family proportions.
- Practice median and 75% quantile are almost exactly 2.0 and 3.0. This may be a coincidence, or the ratio may be generated around integer levels or tied to `design_tier`. Not verified yet.

## Practice composition and tier

| family         | hard | medium | easy | total |
|----------------|------|--------|------|-------|
| independent    | 42   | 3      | 0    | 45    |
| mixed          | 44   | 4      | 0    | 48    |
| multiplicative | 38   | 2      | 0    | 40    |
| shared         | 46   | 5      | 0    | 51    |
| tiny           | 0    | 0      | 16   | 16    |

**Observations**
- Tier is basically puzzle size: hard has 28 to 32 targets, medium 7 to 15, easy (tiny only) 1 to 4.
- `size_tier = "large" if n_targets >= 25 else "small"` separates hard from medium and easy perfectly on practice.
- Scored has 85% large and 15% small, the same split as practice (170 of 200 are hard). Practice is a good proxy for scored.
- Tiny puzzles are probably rare in scored (about 1.6% by an early classifier), so most small puzzles there are medium-like.

## Features by family (practice, hard puzzles)

**Observations**
- No target is in `starting_values` (`frac_in_start = 0`), so `lower_bound = n_targets` (about 30).
- `n_prod`, `n_sum`, `n_diff`, `n_quot` are about 0 everywhere except tiny: no target is one operation away from other targets or starts.
- Independent puzzles have large start values (`log2_max_start` 10.2 vs about 4.7 for the other families) and look separable by `log2_max_start > ~6` (about 22 to 24% of scored).
- Multiplicative puzzles have smaller targets on average (`log2_max_t` 38.9 vs 51 to 52 for the others).
- Shared vs mixed are not separable by size features (an early tree split them only by a `log2_max_t` threshold that is mostly noise). Family counts predicted for scored are unreliable.
- Ratio `value_limit / max(targets)` is 1.0 to 4.0 for all hard families and does not depend on tier. Values above 4 appear only in tiny.

## Structure of targets (large puzzles)

Divisibility by start values vs what random integers would give (mean per puzzle, about 30 targets):

| family         | divisible by a start | chance level | divisible by another target |
|----------------|----------------------|--------------|-----------------------------|
| independent    | 0.24                 | 0.19         | 0.00                        |
| mixed          | 8.68                 | 7.05         | 0.00                        |
| multiplicative | 12.97                | 8.69         | 0.08                        |
| shared         | 12.24                | 7.59         | 0.13                        |

Factorization and shared factors:

| family         | mean prime factors | largest prime, fraction of bits | pairs with gcd >= 1000 (fraction) |
|----------------|--------------------|---------------------------------|-----------------------------------|
| independent    | 4.53               | 0.625                           | 0.000                             |
| mixed          | 5.01               | 0.613                           | 0.002                             |
| multiplicative | 5.03               | 0.595                           | 0.010                             |
| shared         | 5.67               | 0.577                           | 0.012                             |

**Observations**
- Independent targets are indistinguishable from random integers (random reference: about 4.5 prime factors, largest prime about 0.62 of the bits).
- No target is smooth over the primes of the start values (`frac_smooth = 0` in all families); every target has a large prime factor.
- Shared and multiplicative have a weak but real signal: about 4 to 5 targets per puzzle are divisible by a start value beyond chance, and pairs of targets with a large common factor are 15 to 20 times more frequent than for random numbers (about 4 to 5 such pairs per puzzle out of 435).
- A sample of 100 large scored puzzles gives the same values as practice, grouped by predicted family.

## Baseline (sample_submission) and closure

**Observations**
- Instruction format is `[op, a, b, dest]`, e.g. `['/', 0, 0, 4]` makes a 1 in register 4.
- The baseline builds every target from scratch by double-and-add from 1 and ignores starting values and relations between targets: one `/` per program, about one `*` per target (resetting the accumulator), the rest `+`.
- Cost is 1.50 steps per a bit of the target (std 0.02, correlation 0.999 between cost per target and mean log2 of targets). About 1,700 instructions per large puzzle.
- Totals on scored: baseline 1,490,379 vs sum of `lower_bound` 26,898 (about 55 times higher).
- Greedy one-step closure closes 0 targets on hard puzzles (`stuck_frac = 1.0`); only tiny puzzles are partly closed.

## Implications

- `lower_bound` is unreachable for large puzzles; almost all the score comes from them.
- Rough information bound: one instruction chooses among about 2^13 options, while 30 random targets of about 38 bits carry about 1,000 bits, so the floor is on the order of 80 to 100 instructions per large puzzle.
- Realistic target for a good algorithm is on the order of 150 to 300 per large puzzle (5 to 10 times below baseline). These are order-of-magnitude estimates to be checked with a solver.
- Relevant methods: addition sequences for sets of numbers (Bos-Coster, windowed methods, Pippenger/Yao), not one-step closure.
- Register limit (48) is not a blocker: a target only needs to appear once and can be overwritten afterward.