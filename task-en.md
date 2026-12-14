# Santa 2026 - The Elf Calculator

Source: https://www.kaggle.com/competitions/santa-2026

Write arithmetic programs that build large target numbers from small starting values in as few steps as possible.

## Overview

Santa's workshop has a calculator problem. Each toy-making station has to produce a list of exact numbers, but its Elf Calculator can hold only **48 values at a time**. Every instruction adds, subtracts, multiplies, or exactly divides two stored values and replaces the value in one storage slot.

Your task is to write the shortest programs you can for **1,000 puzzles**.

The North Pole's toy-counting calculator is stuck in basic mode just as the holiday rush hits its peak. It can perform only one simple operation at a time, and every extra step slows down the assembly line. How far can you go with just four basic operations?

## Timeline

- **November 18, 2026** - Start Date
- **January 28, 2027** - Final Submission Deadline

## Evaluation

Submissions are evaluated by replaying the arithmetic program for each of the **1,000 scored puzzles**. Your score is the total number of instructions across all 1,000 programs. **Lower is better.** There is no public/private leaderboard split.

```
Score = sum over p = 1..1000 of |program_p|
```

All instructions must be legal. There is **no partial credit**. Each program must follow the calculator rules described on the Data page and must produce every target at least once. If any program is invalid, the whole submission is rejected.

### Submission format

Submit a UTF-8 CSV file with exactly two columns, `id` and `program`, in that order. Include every ID from `scored_0001` through `scored_1000` exactly once. Row order does not affect the score. Each program cell contains a JSON array of instructions.

Kaggle shows a CSV with a complete solution for the toy puzzle from the Data page. Its ID is illustrative and must not be included in a competition submission. Use `sample_submission.csv` for a complete submission with the actual scored IDs.

### Program limits

| Parameter | Limit |
| --- | --- |
| Instructions per program | 4,096 |
| UTF-8 bytes per program cell | 131,072 bytes (128 KiB) |

Every puzzle has a `value_limit` no greater than 10^18. The sample submission uses at most 2,873 instructions for any puzzle.

## Data

### Files

**`puzzles.csv`** - the scored puzzles. Columns:

- `id` - unique puzzle identifier, from `scored_0001` through `scored_1000`.
- `starting_values` - JSON array of starting positive integers. These values occupy registers 0 through `len(starting_values) - 1` at the start.
- `targets` - JSON array of positive integers that the program must produce at least once, in increasing order.
- `value_limit` - the largest value allowed in any register during execution; an integer between 1 and 10^18.
- `registers` - the fifth puzzle column; each puzzle has 48 registers (see Calculator rules).

**`practice_puzzles.csv`** - 200 unscored puzzles, with IDs from `practice_0001` through `practice_0200`. It has the same five puzzle columns as `puzzles.csv`, plus:

- `family` - generator family: `independent`, `shared`, `multiplicative`, `mixed`, or `tiny`.
- `design_tier` - generator difficulty tier: `hard`, `medium`, or `easy`.
- `lower_bound` - the number of targets not already present in `starting_values`, calculated as `len(set(targets) - set(starting_values))`. A single instruction can produce at most one new target, so this is a lower bound on the instruction count. It is generally loose and is not guaranteed to be achievable.

**`sample_submission.csv`** - contains a valid baseline program for every puzzle.

### Calculator rules

Each puzzle has 48 registers, indexed from 0 through 47. Registers 0 through `len(starting_values) - 1` hold the starting values; all other registers are undefined.

1. **Values must be positive integers.** Subtraction is legal only when the first operand is greater than the second.
2. **Division must be exact.** The second operand must divide the first with no remainder.
3. **Every result must be at most `value_limit`.** This includes intermediate values, even if a later instruction would reduce them.
4. **Source registers must be defined.** An undefined register becomes defined after an instruction writes to it.

Repeated source operands are allowed. Initial registers may also be overwritten. The Evaluation page lists the instruction and cell-size limits.

### Worked example

Kaggle's Data page includes a small example that illustrates the file format and rules. It is not one of the scored puzzles. The example puzzle has starting value `3`, targets `1, 2, 5, 8`, and a value limit of `9`. Kaggle gives a program that covers all four targets in four instructions.