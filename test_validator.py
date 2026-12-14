"""Tests for the validator. Only needs validator.py next to it.

    python test_validator.py -v

Basis: the single official example (start=[3], targets=1,2,5,8, limit=9)
and its solution. Known-bad programs ("mutants") are derived from the valid
solution; the validator must reject each one and name the right reason.
"""
import contextlib
import csv
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

import validator as v

START, TARGETS, LIMIT = [3], [1, 2, 5, 8], 9
GOOD = [["/", 0, 0, 1], ["-", 0, 1, 2], ["+", 0, 2, 3], ["+", 0, 3, 4]]


def run(prog, start=START, targets=TARGETS, limit=LIMIT):
    return v.validate_program(prog, start, targets, limit)


class ProgramTests(unittest.TestCase):
    def assertRejected(self, result, fragment):
        ok, _, err = result
        self.assertFalse(ok, "program should be rejected")
        self.assertIn(fragment, err)

    # ---------- valid solution ----------
    def test_official_example_is_valid(self):
        ok, n, err = run(GOOD)
        self.assertTrue(ok, err)
        self.assertEqual(n, 4)

    # ---------- mutations of the valid solution ----------
    def test_drop_last_instruction(self):
        self.assertRejected(run(GOOD[:-1]), "targets not produced")

    def test_swapped_subtraction_operands(self):
        bad = [list(x) for x in GOOD]
        bad[1] = ["-", 1, 0, 2]            # 1 - 3 instead of 3 - 1
        self.assertRejected(run(bad), "not positive")

    def test_lower_limit_catches_intermediate_value(self):
        self.assertRejected(run(GOOD, limit=7), "exceeds limit")   # 8 > 7

    def test_undefined_source(self):
        bad = [list(x) for x in GOOD]
        bad[2] = ["+", 0, 9, 3]
        self.assertRejected(run(bad), "undefined")

    def test_use_register_before_it_is_written(self):
        bad = [GOOD[1], GOOD[0], GOOD[2], GOOD[3]]   # r1 is read before it is written
        self.assertRejected(run(bad), "undefined")

    def test_wrong_destination_breaks_chain(self):
        bad = [list(x) for x in GOOD]
        bad[0] = ["/", 0, 0, 5]            # the 1 now goes to r5, not r1
        self.assertRejected(run(bad), "undefined")

    # ---------- arithmetic rules ----------
    def test_zero_result(self):
        self.assertRejected(run([["-", 0, 0, 1]], [3], [1], 9), "not positive")

    def test_equal_operands_subtraction(self):
        self.assertRejected(run([["-", 0, 0, 0]], [4], [1], 9), "not positive")

    def test_inexact_division(self):
        self.assertRejected(run([["/", 0, 1, 2]], [3, 2], [1], 9), "not exact")

    def test_operand_order_subtraction(self):
        self.assertTrue(run([["-", 0, 1, 2]], [5, 2], [3], 9)[0])   # 5-2
        self.assertFalse(run([["-", 1, 0, 2]], [5, 2], [3], 9)[0])  # 2-5

    def test_operand_order_division(self):
        self.assertTrue(run([["/", 0, 1, 2]], [6, 3], [2], 9)[0])   # 6/3
        self.assertFalse(run([["/", 1, 0, 2]], [6, 3], [2], 9)[0])  # 3/6

    def test_limit_boundary(self):
        prog = [["+", 0, 0, 1]]                                      # 3+3=6
        self.assertTrue(run(prog, [3], [6], 6)[0])                   # == limit
        self.assertRejected(run(prog, [3], [6], 5), "exceeds limit")

    def test_intermediate_over_limit_even_if_reduced_later(self):
        prog = [["*", 0, 0, 1], ["*", 1, 1, 2], ["/", 2, 1, 3]]      # 9, 81, 9
        self.assertRejected(run(prog, [3], [9], 9), "exceeds limit")

    # ---------- registers ----------
    def test_destination_may_equal_source(self):
        self.assertTrue(run([["+", 0, 0, 0]], [3], [6], 9)[0])

    def test_target_stays_covered_after_overwrite(self):
        prog = [["+", 0, 0, 1], ["/", 1, 1, 1]]                      # r1=6, then r1=1
        self.assertTrue(run(prog, [3], [6, 1], 9)[0])

    def test_target_in_start_needs_no_instructions(self):
        ok, n, _ = run([], [3], [3], 9)
        self.assertTrue(ok)
        self.assertEqual(n, 0)

    def test_register_index_bounds(self):
        self.assertTrue(run([["+", 0, 0, 47]], [3], [6], 9)[0])
        for bad_idx in (48, -1, "1", True, 1.0, None):
            with self.subTest(idx=bad_idx):
                self.assertRejected(run([["+", 0, 0, bad_idx]], [3], [6], 9),
                                    "bad register")

    def test_register_defined_after_write(self):
        prog = [["+", 0, 0, 1], ["+", 1, 1, 2]]                      # 6, 12
        self.assertTrue(run(prog, [3], [12], 12)[0])

    # ---------- instruction format ----------
    def test_unknown_operation(self):
        self.assertRejected(run([["^", 0, 0, 1]]), "unknown operation")

    def test_malformed_instructions(self):
        for bad in ([["+", 0, 0]], [{"op": "+"}], ["+", 0, 0, 1], [[]]):
            with self.subTest(ins=bad):
                self.assertFalse(run(bad)[0])

    def test_program_not_a_list(self):
        self.assertFalse(run({"a": 1})[0])

    # ---------- length limits ----------
    def test_instruction_count_limit(self):
        ok_prog = [["/", 0, 0, 0]] * 4096
        self.assertTrue(run(ok_prog, [3], [1, 3], 9)[0])
        self.assertRejected(run([["/", 0, 0, 0]] * 4097, [3], [1, 3], 9),
                            "too many instructions")


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.puzzles = self.path("puzzles.csv")
        with open(self.puzzles, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["id", "starting_values", "targets", "value_limit", "registers"])
            w.writerow(["p1", "[3]", "[1, 2, 5, 8]", 9, 48])
            w.writerow(["p2", "[3]", "[6]", 9, 48])

    def path(self, name):
        return os.path.join(self.dir.name, name)

    def submit(self, rows, header=("id", "program")):
        p = self.path("sub.csv")
        with open(p, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(header)
            for r in rows:
                w.writerow(r)
        return p

    def check(self, sub):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            ok = v.validate_submission(self.puzzles, sub)
        return ok, buf.getvalue()

    P1 = json.dumps(GOOD)
    P2 = json.dumps([["+", 0, 0, 1]])

    def test_valid_submission_and_score(self):
        ok, out = self.check(self.submit([("p1", self.P1), ("p2", self.P2)]))
        self.assertTrue(ok, out)
        self.assertIn("Score (total instructions): 5", out)   # 4 + 1

    def test_row_order_does_not_matter(self):
        ok, _ = self.check(self.submit([("p2", self.P2), ("p1", self.P1)]))
        self.assertTrue(ok)

    def test_wrong_header(self):
        ok, _ = self.check(self.submit([("p1", self.P1)], header=("program", "id")))
        self.assertFalse(ok)

    def test_missing_id(self):
        ok, out = self.check(self.submit([("p1", self.P1)]))
        self.assertFalse(ok)
        self.assertIn("p2: missing", out)

    def test_duplicate_id(self):
        ok, out = self.check(self.submit(
            [("p1", self.P1), ("p1", self.P1), ("p2", self.P2)]))
        self.assertFalse(ok)
        self.assertIn("duplicate", out)

    def test_extra_id(self):
        ok, out = self.check(self.submit(
            [("p1", self.P1), ("p2", self.P2), ("example_0001", self.P1)]))
        self.assertFalse(ok)
        self.assertIn("unknown id", out)

    def test_invalid_json(self):
        ok, out = self.check(self.submit([("p1", "[[oops"), ("p2", self.P2)]))
        self.assertFalse(ok)
        self.assertIn("invalid JSON", out)

    def test_one_bad_program_rejects_whole_file_and_no_score(self):
        ok, out = self.check(self.submit([("p1", json.dumps(GOOD[:-1])),
                                          ("p2", self.P2)]))
        self.assertFalse(ok)
        self.assertNotIn("Score", out)

    def test_cell_size_limit(self):
        base = self.P1
        exact = base + " " * (131072 - len(base.encode()))        # exactly 128 KiB
        self.assertEqual(len(exact.encode()), 131072)
        ok, out = self.check(self.submit([("p1", exact), ("p2", self.P2)]))
        self.assertTrue(ok, out)
        ok, out = self.check(self.submit([("p1", exact + " "), ("p2", self.P2)]))
        self.assertFalse(ok)
        self.assertIn("bytes", out)

    def test_cli_exit_codes(self):
        here = os.path.dirname(os.path.abspath(v.__file__))
        script = os.path.join(here, "validator.py")
        good = self.submit([("p1", self.P1), ("p2", self.P2)])
        r = subprocess.run([sys.executable, script, self.puzzles, good],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)
        bad = self.submit([("p1", self.P1)])
        r = subprocess.run([sys.executable, script, self.puzzles, bad],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)


if __name__ == "__main__":
    unittest.main()
