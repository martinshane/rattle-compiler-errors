#!/usr/bin/env python3
"""refused.py LOG: is every case in refused/ refused with the error that data/refusals.json gives for it?

LOG is written by refused.sh. Upstream's own cases aren't copied here; its unsupported_test replays them."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import refusals  # noqa: E402

errors = refusals.errors(Path(sys.argv[1]).read_text(encoding="utf-8"))
cases = [(entry["key"], case) for entry in refusals.load() for case in entry["refused"] if "at" in case]
missing = 0
for key, case in cases:
    file, first, last = case["at"]
    if not any(refusals.fits(case["error"], error["text"]) and error["place"].split(":")[0] == file
               and first <= int(error["place"].split(":")[1]) <= last for error in errors):
        missing += 1
        print(f"{key}: no such error in {file}, lines {first} to {last}: {case['error']}")
print(f"{len(cases) - missing} of {len(cases)} cases refused as stated")
sys.exit(missing > 0 or not cases)
