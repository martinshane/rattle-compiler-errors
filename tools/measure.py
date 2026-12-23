#!/usr/bin/env python3
"""measure.py LOG_DIR: how often the look-up finds the right limit, on the output of upstream's own refused cases.

Each error's place says which case it came from, so the right key is known. The quoted line is the case's own, which
makes this easier than your code will be; `without the quoted line` is the look-up by the error's words alone."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import refusals  # noqa: E402

entries = refusals.load()
where = {}
for entry in entries:
    for case in entry["refused"]:
        if case["file"]:
            path, line = case["file"].split("#L")
            where.setdefault(path.split("unsupported/")[1], []).append((int(line), entry["key"], case))
total, best, three, alone, any_goal, missed, reached = 0, 0, 0, 0, 0, [], set()
for log in sorted(Path(sys.argv[1]).glob("*.log")):
    for error in refusals.errors(log.read_text()):
        place = re.search(r"unsupported/(.+?):(\d+)", error["place"]) or re.search(r"(\w+/src/.+?):(\d+)", error["place"])
        if not place:
            continue
        above = [it for it in sorted(where.get(place[1], []), key=lambda it: it[0]) if it[0] <= int(place[2])]
        if not above:
            continue
        _, key, case = above[-1]
        if not refusals.fits(case["error"], error["text"]):
            continue
        reached.add((place[1], above[-1][0]))
        if case["error"] in refusals.ANY_GOAL:
            any_goal += 1
            continue
        total += 1
        keys = [e["key"] for _, e, _ in refusals.look_up(error, entries)]
        best += keys[0] == key
        three += key in keys[:3]
        alone += key in [e["key"] for _, e, _ in refusals.look_up({**error, "quoted": []}, entries)][:3]
        if key not in keys[:3]:
            missed.append((key, keys[:3], error["message"][:80]))
cases = sum(len(v) for v in where.values())
print(f"{total} errors from {len(reached)} of {cases} cases; {any_goal} more are unproved goals, which are left out")
print(f"right limit first: {best}, among the first three: {three}; without the quoted line, among the first three: {alone}")
for it in missed:
    print("  missed", *it)
