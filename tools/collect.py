#!/usr/bin/env python3
"""collect.py UPSTREAM_RATTLE_DIR LEDGER REFUSED_LOG: make data/refusals.json.

One entry for each limit that upstream lists under "What is unsupported" (its README, with a refused case and words of
the error for each, Apache-2.0) and for which we have a changed case that passes the compiler. Then the statements that
no rule proves, the forms that end in "compiler bug" and the language's other rules, with refused cases of our own:
for those the error is the one that the compiler gave, in REFUSED_LOG (from refused.sh). Last the mistakes in contracts
and proofs, which data/mistakes.json lists: each must be refused in that log as it states."""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from refusals import errors, fits  # noqa: E402


def blocks(text):
    """name -> (comment above, source) of each top-level `pub mod`."""
    lines, out, i = text.split("\n"), {}, 0
    while i < len(lines):
        head = re.match(r"(?:pub )?(?:mod|(?:unsafe )?fn) (\w+)\b", lines[i])
        if head and not lines[i].endswith(";"):
            end = next(k for k in range(i, len(lines)) if lines[k] == "}" or (k == i and lines[k].endswith("{}")))
            top = i
            while top and re.match(r"//(?!!)|#\[", lines[top - 1]):
                top -= 1
            out[head[1]] = (lines[top:i], lines[i:end + 1], top + 1)
            i = end
        i += 1
    return out


def variant(crate, name, found, proofs):
    above, body, _ = found
    says = " ".join(x.removeprefix("//").strip() for x in above if x.startswith("//"))
    return {"crate": crate, "name": name, "says": says, "code": dedent(body), "by_hand": proofs}


def dedent(lines):
    if not re.match(r"(?:pub )?mod ", lines[0]):
        return "\n".join(lines)
    return "\n".join(line.removeprefix("    ") for line in lines[1:-1]).strip("\n")


# Errors that many mistakes give, so finding one says nothing about a limit.
COMMON = ("has goals that", "borrowed value doesn't live", "a lifetime may not live long enough", "these generic arguments don't fit", "`Node` doesn't implement `Send`")


def template(message, code):
    """The message with every name that only the case has replaced by a gap."""
    def gap(chunk):
        own = set(re.findall(r"(?:fn|struct|enum|trait|type|let|mod)\s+(?:mut\s+)?(\w+)", code)) | set(re.findall(r"<([A-Z])\b", code))
        return "`..`" if own & set(re.findall(r"\w+", chunk[1])) or re.search(r"[a-z]\d+-|\{the |closure", chunk[1]) else chunk[0]
    return re.sub(r"`([^`]*)`", gap, message)


def own_cases(told):
    """key -> refused cases of ours, each with the first error that the compiler gave for it."""
    out = {}
    for path in sorted((HERE / "refused").glob("*/src/*.rt")):
        text, place = path.read_text(), str(path.relative_to(HERE / "refused"))
        whole = path.name != "lib.rt"
        parts = {path.stem: ([], text.rstrip("\n").split("\n"), 1)} if whole else blocks(text)
        for name, (above, body, top) in parts.items():
            key = re.fullmatch(r"([bdq])(\d+)\w*", name)
            if not key:
                continue
            first = top + len(above)
            at = [place, first, first + len(body) - 1]
            code = "\n".join(body) if whole else dedent(body)
            for error in told:
                file, line = (error["place"].split(":") + ["0"])[:2]
                if file == place and at[1] <= int(line) <= at[2] and not any(it in error["message"] for it in COMMON):
                    out.setdefault(key[1].upper() + key[2], []).append(
                        {"file": "", "at": at, "name": name, "error": template(error["message"], code), "code": code})
                    break
    return out


def mistakes(told):
    """The entries of data/mistakes.json. Stops if the compiler didn't refuse one, or refused it with another error."""
    out = []
    for key, it in json.loads((HERE / "data/mistakes.json").read_text()).items():
        name = key.lower()
        place = f"{name}_refused/{it['file']}"
        if not any(error["place"].startswith(place + ":") and fits(it["error"], error["text"]) for error in told):
            sys.exit(f"{key}: no such error at {place}")
        refused, passes = (HERE / "refused" / place).read_text().rstrip("\n"), (HERE / "cases" / name / it["file"]).read_text().rstrip("\n")
        given = [path for path in ["proofs/Invariants.antt"] if (HERE / "cases" / name / path).exists()]
        out.append({"key": key, "limit": it["limit"], "cost": "",
                    "refused": [{"file": "", "at": [place, 1, len(refused.split("\n"))], "in": it["file"], "name": name, "error": it["error"],
                                 "code": refused.replace(f"{name}_refused", name)}],
                    "changed": [{"crate": name, "name": name, "says": it["says"], "code": passes, "by_hand": given}]})
    return out


def main():
    upstream, ledger, told = Path(sys.argv[1]), Path(sys.argv[2]), errors(Path(sys.argv[3]).read_text())
    spaces = sorted(p.parent.parent for p in (HERE / "cases").glob("*/src/lib.rt"))
    base = upstream / "compiler/proving/proof-terms"
    readme = (base / "README.md").read_text().split("\n")
    ours = {}
    for ws in spaces:
        for name, found in blocks((ws / "src/lib.rt").read_text()).items():
            key = re.fullmatch(r"([a-z])(\d+)\w*", name)
            if key:
                proofs = sorted(str(p.relative_to(ws)) for p in (ws / "proofs").rglob("*.antt")
                                if re.search(rf"\b{name}-", p.read_text())) if (ws / "proofs").is_dir() else []
                ours.setdefault(key[1].upper() + key[2], []).append((ws.name, name, found, proofs))
    cases = {}
    for path in sorted((base / "tests/unsupported").glob("*/src/*.rt")):
        for name, (above, body, line) in blocks(path.read_text()).items():
            words = " ".join(it.removeprefix("//").strip() for it in above if it.startswith("//"))
            got = re.search(r"Limit: (.*?) Error: (.*?)(?: Wrong: (.*))?$", words)
            if got:
                cases[(str(path.relative_to(upstream.parent)), line)] = (name, got, body)
    out, without, own = [], [], own_cases(told)
    for row in ledger.read_text().split("\n")[1:]:
        cell = row.split("\t")
        if cell[0] in own:
            path, line = cell[2].split("#L")
            said = (upstream.parent / path).read_text().split("\n")[int(line.split("-")[0]) - 1].removeprefix("- ")
            note = re.search(r"passes a full recheck[:( ]+(.*?)\)?: reuse", cell[7])
            changed = [variant(*it) for it in ours.get(cell[0], [])]
            if changed:
                out.append({"key": cell[0], "limit": said, "refused": own[cell[0]], "changed": changed, "cost": note[1] if note else ""})
            else:
                without.append(cell[0])
            continue
        if not cell[0].startswith("P"):
            continue
        said = readme[int(cell[0][1:]) - 1].removeprefix("- ")
        refused = []
        for place in cell[5].split(";"):
            path, line = place.split("#L")
            hit = next((v for (p, at), v in cases.items() if p == path and at <= int(line) <= at + 5), None)
            if hit:
                refused.append({"file": place, "name": hit[0], "error": hit[1][2], "code": dedent(hit[2])})
        if not refused:
            sys.exit(f"{cell[0]}: no refused case at {cell[5]}")
        elsewhere = re.search(r"as case p(\d+)", cell[7])
        changed = [variant(*it) for it in ours.get(cell[0], []) or ours.get("P" + elsewhere[1] if elsewhere else "", [])]
        note = re.search(r"passes a full recheck \(([^)]*)\)", cell[7])
        entry = {"key": cell[0], "limit": said, "refused": refused, "changed": changed, "cost": note[1] if note else ""}
        if not changed:
            without.append(cell[0])
            entry["cost"] = cell[7].split(": reuse")[0]
        out.append(entry)
    out += mistakes(told)
    (HERE / "data").mkdir(exist_ok=True)
    (HERE / "data/refusals.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(len(out), "limits,", sum(len(e["refused"]) for e in out), "refused cases,", sum(len(e["changed"]) for e in out), "changed cases; none for", without)


main()
