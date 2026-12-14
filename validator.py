"""Submission validator for Santa 2026 - The Elf Calculator.

Usage:
    python validator.py puzzles.csv sample_submission.csv
    python validator.py puzzles.csv my_submission.csv --show-errors 20
    python validator.py --selftest

Instruction format (Data page): ["op", i, j, d]
    registers[d] = registers[i] op registers[j]
Both operands are read before the write, so d may equal i or j.
All format parsing lives in parse_instruction().
"""
import argparse
import csv
import json
import sys

MAX_INSTRUCTIONS = 4096
MAX_CELL_BYTES = 131072
OPS = ("+", "-", "*", "/")


def parse_instruction(ins):
    """Convert a JSON instruction ["op", i, j, d] into (op, a, b, dst)."""
    if not isinstance(ins, list) or len(ins) != 4:
        raise ValueError("instruction must be a list of 4 elements")
    op, dst, a, b = ins
    return op, dst, a, b


def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def validate_program(program, starting_values, targets, value_limit, n_regs=48):
    """Return (ok, instruction_count, error_message)."""
    if not isinstance(program, list):
        return False, 0, "program is not a JSON array"
    n = len(program)
    if n > MAX_INSTRUCTIONS:
        return False, n, f"too many instructions: {n} > {MAX_INSTRUCTIONS}"

    regs = [None] * n_regs
    for i, v in enumerate(starting_values):
        regs[i] = v

    # Targets already present in the starting values count as covered
    # (this matches how lower_bound is defined in practice_puzzles.csv).
    remaining = set(targets) - set(starting_values)

    for step, ins in enumerate(program):
        try:
            op, a, b, dst = parse_instruction(ins)
        except Exception as e:  # noqa: BLE001
            return False, n, f"step {step}: cannot parse {ins!r} ({e})"

        if op not in OPS:
            return False, n, f"step {step}: unknown operation {op!r}"
        for name, idx in (("a", a), ("b", b), ("dst", dst)):
            if not _is_int(idx) or not (0 <= idx < n_regs):
                return False, n, f"step {step}: bad register {name}={idx!r}"
        if regs[a] is None or regs[b] is None:
            return False, n, f"step {step}: undefined source register"

        x, y = regs[a], regs[b]
        if op == "+":
            r = x + y
        elif op == "-":
            if x <= y:
                return False, n, f"step {step}: {x} - {y} is not positive"
            r = x - y
        elif op == "*":
            r = x * y
        else:  # "/"
            if x % y != 0:
                return False, n, f"step {step}: {x} / {y} is not exact"
            r = x // y

        if r <= 0:
            return False, n, f"step {step}: result {r} is not positive"
        if r > value_limit:
            return False, n, f"step {step}: result {r} exceeds limit {value_limit}"

        regs[dst] = r
        remaining.discard(r)

    if remaining:
        miss = sorted(remaining)
        return False, n, f"targets not produced: {miss[:5]}{'...' if len(miss) > 5 else ''}"
    return True, n, ""


def load_puzzles(path):
    csv.field_size_limit(sys.maxsize)
    puzzles = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            puzzles[row["id"]] = {
                "start": json.loads(row["starting_values"]),
                "targets": json.loads(row["targets"]),
                "limit": int(row["value_limit"]),
                "regs": int(row.get("registers") or 48),
            }
    return puzzles


def validate_submission(puzzles_path, submission_path, show_errors=10):
    puzzles = load_puzzles(puzzles_path)
    csv.field_size_limit(sys.maxsize)

    with open(submission_path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if header != ["id", "program"]:
            print(f"FAIL: header must be ['id', 'program'], got {header}")
            return False
        rows = list(reader)

    seen = {}
    problems = []
    for row in rows:
        if len(row) != 2:
            problems.append(f"row with {len(row)} columns: {row[:1]}")
            continue
        pid, cell = row
        if pid in seen:
            problems.append(f"{pid}: duplicate id")
        seen[pid] = cell

    for pid in puzzles:
        if pid not in seen:
            problems.append(f"{pid}: missing")
    for pid in seen:
        if pid not in puzzles:
            problems.append(f"{pid}: unknown id (not in puzzles.csv)")

    total = 0
    n_ok = 0
    for pid, p in puzzles.items():
        if pid not in seen:
            continue
        cell = seen[pid]
        nbytes = len(cell.encode("utf-8"))
        if nbytes > MAX_CELL_BYTES:
            problems.append(f"{pid}: cell is {nbytes} bytes > {MAX_CELL_BYTES}")
            continue
        try:
            program = json.loads(cell)
        except json.JSONDecodeError as e:
            problems.append(f"{pid}: invalid JSON ({e})")
            continue
        ok, n, err = validate_program(
            program, p["start"], p["targets"], p["limit"], p["regs"]
        )
        if ok:
            n_ok += 1
            total += n
        else:
            problems.append(f"{pid}: {err}")

    print(f"puzzles: {len(puzzles)}, valid programs: {n_ok}")
    if problems:
        print(f"INVALID submission, {len(problems)} problem(s):")
        for msg in problems[:show_errors]:
            print("  -", msg)
        if len(problems) > show_errors:
            print(f"  ... and {len(problems) - show_errors} more")
        return False
    print(f"OK. Score (total instructions): {total}")
    return True


def selftest():
    # Official example: start=[3], targets=1,2,5,8, limit=9.
    prog = [["/", 0, 0, 1], ["-", 0, 1, 2], ["+", 0, 2, 3], ["+", 0, 3, 4]]
    ok, n, err = validate_program(prog, [3], [1, 2, 5, 8], 9)
    assert ok and n == 4, err
    # The destination may equal a source; a target that is already in the
    # start values stays covered after its register is overwritten.
    assert validate_program([["+", 0, 0, 0]], [3], [6], 9)[0]
    assert validate_program([["/", 0, 0, 0]], [3], [1, 3], 9)[0]
    # Rule violations must be caught.
    assert not validate_program([["-", 0, 0, 1]], [3], [1], 9)[0]          # 3-3=0
    assert not validate_program([["*", 0, 0, 1]], [3], [9], 8)[0]          # > limit
    assert not validate_program([["+", 0, 5, 1]], [3], [6], 9)[0]          # undefined src
    assert not validate_program([["/", 0, 0, 1]], [3], [1, 2], 9)[0]       # target missing
    assert not validate_program([["/", 0, 1, 2]], [3, 2], [1], 9)[0]       # 3/2 not exact
    assert not validate_program([["+", 0, 0, 48]], [3], [6], 9)[0]         # bad dst
    assert not validate_program([["^", 0, 0, 1]], [3], [6], 9)[0]          # bad op
    print("selftest passed")


def show_sample(path, k):
    csv.field_size_limit(sys.maxsize)
    with open(path, newline="", encoding="utf-8") as f:
        for i, row in enumerate(csv.DictReader(f)):
            if i >= k:
                break
            print(row["id"], row["program"][:300])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("puzzles", nargs="?")
    ap.add_argument("submission", nargs="?")
    ap.add_argument("--show-errors", type=int, default=10)
    ap.add_argument("--show-sample", type=int, metavar="K",
                    help="print the first K programs from the submission file and exit")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        selftest()
        sys.exit(0)
    if args.show_sample:
        show_sample(args.submission or args.puzzles, args.show_sample)
        sys.exit(0)
    if not (args.puzzles and args.submission):
        ap.error("both puzzles.csv and submission.csv are required")
    sys.exit(0 if validate_submission(args.puzzles, args.submission, args.show_errors) else 1)