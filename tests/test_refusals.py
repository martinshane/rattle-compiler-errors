"""python3 -m unittest discover tests: the look-up itself. It doesn't run the Rattle compiler."""
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import refusals  # noqa: E402

LOG = """INFO: Analyzed target //x:x
error: {error}
  --> src/lib.rt:12:5
   |
12 |     Box::pin(async {{ 1 }})
   |     ^^^^^^^^^^^^^^^^^^^^^
    prove the function as `case-by_hand` in proofs/
ERROR: Build did NOT complete successfully
"""


def run(log, *args):
    return subprocess.run([sys.executable, str(HERE / "refusals.py"), *args], input=log, capture_output=True, text=True)


class LookUp(unittest.TestCase):
    entries = refusals.load()

    def test_every_case_is_found_by_its_own_error(self):
        for entry in self.entries:
            for case in entry["refused"]:
                if case["error"] in refusals.ANY_GOAL:
                    continue
                phrase = case["error"].replace("`..`", "`name`")
                got = refusals.look_up({"text": phrase, "quoted": case["code"].split("\n")}, self.entries)
                self.assertIn(entry["key"], [e["key"] for _, e, _ in got], phrase)

    def test_every_entry_says_what_to_write_or_why_not(self):
        for entry in self.entries:
            self.assertTrue(entry["refused"] and entry["limit"])
            self.assertTrue(entry["changed"] or entry["cost"], entry["key"])
            for changed in entry["changed"]:
                self.assertNotIn(changed["code"], [case["code"] for case in entry["refused"]], entry["key"])

    def test_the_quoted_source_ranks_the_matches(self):
        out = run(LOG.format(error="no proof can be generated yet for a call that needs a bound between lifetimes")).stdout
        self.assertIn("P119", out)
        self.assertIn("fn case<T: 'static>()", out)
        self.assertLess(out.index("P119"), min([out.index(k) for k in ("P115", "P118") if k in out] or [len(out)]))

    def test_an_unproved_goal_is_not_a_limit(self):
        got = run(LOG.format(error="`case` has goals that its tactic doesn't prove"))
        self.assertEqual(got.returncode, 1)
        self.assertIn("not a limit of the compiler", got.stdout)
        self.assertNotIn("passes", got.stdout)

    def test_other_errors_and_no_error(self):
        self.assertIn("not one of the limits", run(LOG.format(error="nothing named `x` is in scope")).stdout)
        got = run("INFO: Build completed successfully\n")
        self.assertEqual((got.returncode, got.stdout), (1, ""))

    def test_our_cases_are_the_files_that_are_checked(self):
        for entry in self.entries:
            for case in entry["refused"]:
                if "at" not in case:
                    continue
                path, first, last = case["at"]
                text = "\n".join((HERE / "refused" / path).read_text().split("\n")[first - 1:last])
                for line in case["code"].split("\n"):
                    self.assertIn(line.strip(), text.replace("_refused", ""), entry["key"])

    def test_an_error_in_a_proof_names_its_file(self):
        out = run(LOG.format(error="a tuple or record literal needs a type here; use a typed `let`")).stdout
        self.assertIn("M01", out)
        self.assertIn("refused (specs/Lib.antt)", out)

    def test_a_missing_file_and_key(self):
        self.assertEqual(run("", "no-such-file").returncode, 2)
        self.assertEqual(run("", "--key", "P9999").returncode, 2)
        self.assertEqual(run("", "--key", "p119").returncode, 0)


if __name__ == "__main__":
    unittest.main()
