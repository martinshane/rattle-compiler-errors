# Rattle compiler errors: what a refusal means, and code that passes

For [Anthropic's Rattle language](https://github.com/anthropics/rattle). [Apache-2.0](LICENSE), with parts from Rattle itself:
see [NOTICE](NOTICE). The project is independent of Anthropic.

Rattle sometimes says "no proof can be generated yet for ..." about code that is fine, or refuses a contract or a proof for a
reason that takes a while to see. `refusals.py` reads the compiler's output and shows, for each error that it knows, the rule
behind it, a small case that is refused in the same way, and a changed version that the compiler proves.

    bazel build //... 2>&1 | python3 refusals.py
    python3 refusals.py --key P119

It needs Python 3.9 and nothing else. It covers 275 rules at Rattle 3237c149:

- 206 limits that Rattle lists as unsupported (keys with P), and 28 other limits and rules of the language (B, D and Q);
- 41 mistakes in contracts and proofs (M). 15 come from the logs and notes of our own projects, and M16 came up while writing
  these cases. The other 25 we made on purpose, from the compiler's list of messages about contracts, from habits of
  Rust and, for the last two, from saved logs.
  For most of the 41 the message already says what is wrong. The entry adds what the fixed code looks like.

273 have a changed version. The other two, P120 and P155, have to stay refused.

## What it doesn't do

- **It says nothing about a goal that isn't proved**, nor about two types that differ. That is about your code, its contract or its
  proof. Rattle's own `skills/rattle/references/errors.md` has a table of common causes: read that first.
- **It knows a minority of the errors that people get.** `tools/survey.py` counts them in saved compiler output:

  | output from | errors | named here | unproved goals | not known |
  |---|---|---|---|---|
  | our own projects (parsers, a TLS client, a hash) | 432 | 69 | 123 | 240 |
  | 11 public projects of other people | 486 | 207 | 94 | 185 |

  In our own, all 69 are M entries, which were partly taken from those logs. In the others, 202 are M14, and 200 of these come from
  two projects that broke their code on purpose, which moved or removed the facts that their proofs name. So neither count says
  how often it helps in ordinary work. Three were limits of the compiler. Code with many generics, `async`, `dyn` or borrowed
  closures should meet those more.

  Adding M17 to M41 named only 7 more of these 918 errors. Most of the unknown ones are steps of a proof: two types that differ, or a
  tactic that finds nothing. A table can't help with those, so we stopped adding entries here.
- The cases are small. Your code may need another change, and some changes cost something; the note says what.
- An error can belong to several rules. The best three are shown, by how much of your line is in the case. That order is a guess.

## How it was checked

`bash check.sh` in the toolchain container, from a checkout beside Rattle's, runs the first two. With `--upstream` it also runs the third.
The [workflow](.github/workflows/check.yml) runs it on GitHub without `--upstream`:
[results](https://github.com/martinshane/rattle-compiler-errors/actions/workflows/check.yml).

- `cases/` has the changed versions, and all of them pass a full recheck, without the packed library proofs. A clean run of
  `check.sh --upstream` with every case listed here passed before publication, from an empty cache (49 minutes for this part,
  10.3 GiB at the peak). That was on the author's machine.
- `refused/` has the 69 refused cases that are ours. Each gives the stated error at its own lines. With the changed version of M16 or
  M20 in place of the refused one, that check fails and names the entry.
- Upstream's 277 refused cases were run again, and each gave an error with the words listed here. On those 273 errors the right limit came
  first 265 times and among the first three 271 times (`tools/measure.py`), or 252 times by the error's words alone. That is the easy
  test: the quoted line is the case's own.

Trying to reproduce a mistake also corrected our notes: a `pub` import may rename a constructor, unless it is a generated one with two
or more fields (M05).

For unproved goals, [Rattle Goals](https://github.com/rattle-stack/tools) picks the goal and its values out of a log.

[TRUST.md](TRUST.md) says what each check does and doesn't show.

Written by Claude Opus 5.6 under Shane Martin's direction, with no separate review.
