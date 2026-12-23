# What each check shows

- **A changed version passes.** `cases/` is built with `--config=recheck`, so Rattle checks every proof, its library's too. That
  relies on what any Rattle proof relies on (see upstream's `docs/THREAT_MODEL.md`). It says that the version is proved, and not
  that it does the same as yours.
- **A refused version is refused with the stated error.** `tools/refused.sh` builds the 69 cases that are ours, and
  `tools/refused.py` looks for each error at the case's own lines. Upstream's 277 cases aren't copied as crates: `check.sh --upstream`
  runs upstream's test, which replays them. Here the library's proofs come ready-made with the toolchain.
- **The two belong together.** Nothing checks that. The pairs were written by an AI model and nobody has reviewed them.
- **The look-up finds the right entry.** That was measured only on upstream's own cases (README). It compares words, and can be wrong.

The compiler comes from the image `ghcr.io/martinshane/rattle-toolchain`, by the same author. `check.sh` compares its SHA-256 with
`f33002fb...747e0`, which others have also got from their own bootstraps. Another revision of Rattle may refuse other code, or word
its errors differently.
