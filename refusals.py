#!/usr/bin/env python3
"""refusals.py [LOG] [--all] [--json]: what to write when Rattle refuses your code or its proof.

Reads the compiler's output (a file, or standard input) and looks each error up among the limits that Rattle lists
itself and some mistakes that are easy to make in contracts and proofs. For each it shows the limit, a small case that is refused with that error, and a changed version that passed the
compiler at the revision named in data/about.json. `refusals.py --key P119` shows one limit, `--list` all of them.
It needs Python 3.9 or later, and nothing else. It only looks things up: your own code may need another change."""
import argparse
import json
import re
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
SHOWN = 3
# A goal that isn't proved ends in this error, whatever the cause, so it says nothing about a limit.
ANY_GOAL = "has goals that its tactic doesn't prove"


def load():
    return json.loads((DATA / "refusals.json").read_text(encoding="utf-8"))


def errors(log):
    """The compiler's errors in a log: each with its text and the source lines that it quotes."""
    found, block = [], None
    for line in re.sub(r"\x1b\[[0-9;]*m", "", log).split("\n"):
        if line.startswith("error:"):
            block = [line]
            found.append(block)
        elif block is not None:
            if re.match(r"(?:warning|note|ERROR|INFO|FAILED|Target)\b", line):
                block = None
            else:
                block.append(line)
    out = []
    for block in found:
        quoted = [m[1] for line in block if (m := re.match(r"\s*\d+ \|(.*)", line))]
        place = next((m[1] for line in block if (m := re.match(r"\s*--> (\S+)", line))), "")
        text = " ".join(line.strip() for line in block if not re.match(r"\s*(?:\d+ \||\||-->)", line))
        out.append({"message": block[0].removeprefix("error:").strip(), "text": text, "quoted": quoted, "place": place})
    return out


def is_goal(error):
    return "has goals that" in error["message"]


def words(code):
    return set(re.findall(r"[A-Za-z_]\w+|'\w+|[&*]|::|->|=>|\|", code))


def close(quoted, code):
    """How much of the quoted source is in the case, from 0 to 1. Names that are only yours count against it too."""
    mine = words("\n".join(quoted))
    return len(mine & words(code)) / len(mine) if mine else 0.0


def fits(phrase, text):
    """Is this error's phrase in the text? `..` stands for a name, or for a part of one."""
    parts = re.split(r"(`[^`]*\.\.[^`]*`)", phrase)
    return re.search("".join("[^`]*".join(map(re.escape, part.split(".."))) if i % 2 else re.escape(part) for i, part in enumerate(parts)), text) is not None


def look_up(error, entries):
    """The entries that have a refused case with this error, best first."""
    ranked = []
    for entry in entries:
        scores = [(len(case["error"]) / 200 + close(error["quoted"], case["code"]), i)
                  for i, case in enumerate(entry["refused"]) if case["error"] not in ANY_GOAL and fits(case["error"], error["text"])]
        if scores:
            score, i = max(scores, key=lambda it: (it[0], -it[1]))
            ranked.append((score, entry, entry["refused"][i]))
    return sorted(ranked, key=lambda it: -it[0])


def indent(code):
    return "\n".join("      " + line if line else "" for line in code.split("\n"))


def show(entry, case=None):
    case = case or entry["refused"][0]
    place = f" ({case['in']})" if "in" in case else ""
    lines = [f"  {entry['key']}: {entry['limit']}", f"    refused{place}:", indent(case["code"])]
    for changed in entry["changed"]:
        says = f" ({changed['says'].rstrip('.')})" if changed["says"] else ""
        lines += [f"    passes{says}:", indent(changed["code"])]
        if changed["by_hand"]:
            lines.append(f"      with a proof by hand, in cases/{changed['crate']}/{changed['by_hand'][0]}")
    if entry["cost"]:
        lines.append(f"    note: {entry['cost']}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("log", nargs="?")
    parser.add_argument("--key", help="show one limit")
    parser.add_argument("--list", action="store_true", help="list every limit")
    parser.add_argument("--all", action="store_true", help=f"show every match, not the best {SHOWN}")
    parser.add_argument("--json", action="store_true", help="print the matches as JSON")
    args = parser.parse_args()
    entries = load()
    if args.list:
        for entry in entries:
            print(f"{entry['key']}  {entry['limit']}")
        return 0
    if args.key:
        entry = next((e for e in entries if e["key"].lower() == args.key.lower()), None)
        if entry is None:
            print(f"no limit has the key {args.key}; see --list", file=sys.stderr)
            return 2
        print(show(entry))
        return 0
    if args.log:
        try:
            log = Path(args.log).read_text(encoding="utf-8", errors="replace")
        except OSError as why:
            print(f"can't read {args.log}: {why.strerror}", file=sys.stderr)
            return 2
    else:
        log = sys.stdin.read()
    found, seen, unknown = errors(log), set(), 0
    results = []
    for error in found:
        if (error["place"], error["message"]) in seen:
            continue
        seen.add((error["place"], error["message"]))
        ranked = look_up(error, entries)
        unknown += not ranked
        results.append((error, ranked if args.all else ranked[:SHOWN], len(ranked)))
    if args.json:
        print(json.dumps([{"message": e["message"], "place": e["place"], "matches": [x["key"] for _, x, _ in r]} for e, r, _ in results], indent=1))
        return 0 if results and not unknown else 1
    for error, ranked, count in results:
        print(f"{error['place'] or 'error'}: {error['message']}")
        for _, entry, case in ranked:
            print(show(entry, case))
        if not count:
            print("  " + ("a goal isn't proved: that is about your code, its contract or its proof, and not a limit of the compiler. Rattle's own "
                          "skills/rattle/references/errors.md lists common causes" if is_goal(error)
                          else "not one of the limits listed here"))
        elif count > len(ranked):
            print(f"  {count - len(ranked)} more limits give this error; --all shows them")
        print()
    if not results:
        print("no `error:` line in this log", file=sys.stderr)
    return 0 if results and not unknown else 1


if __name__ == "__main__":
    sys.exit(main())
