#!/usr/bin/env python3
"""survey.py DIR...: what the look-up says about the compiler output that is saved in each project, one line each.

An error counts once for each place and message. `goal`: a goal that isn't proved. `none`: no entry fits."""
import collections
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import refusals  # noqa: E402

entries, total = refusals.load(), collections.Counter()
for root in map(Path, sys.argv[1:]):
    count, seen = collections.Counter(), set()
    for path in root.rglob("*"):
        if ".git" in path.parts or path.suffix in (".rt", ".rs", ".antt") or not path.is_file() or path.stat().st_size > 3e7:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if path.suffix in (".json", ".jsonl"):
            text = text.replace("\\n", "\n").replace('\\"', '"')
        for error in refusals.errors(text) if "error:" in text else []:
            if not re.search(r"\.(rt|rs|antt):", error["place"]) or (error["place"], error["message"]) in seen:
                continue
            seen.add((error["place"], error["message"]))
            ranked = refusals.look_up(error, entries)
            count[ranked[0][1]["key"] if ranked else "goal" if refusals.is_goal(error) else "none"] += 1
    total += count
    print(root.name, sum(count.values()), dict(count.most_common()))
print("all", sum(total.values()), dict(total.most_common()))
