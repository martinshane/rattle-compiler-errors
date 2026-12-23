#!/bin/bash
# refused.sh LOG: build every case in refused/ and write the compiler's output to LOG. All of them must be refused, which
# refused.py checks. Run it where ../rattle has upstream's checkout with a built compiler. The library's own proofs are
# taken from the packed set: they don't matter here.
cd "$(dirname "$0")/../refused" || exit 2
log=$(realpath -m "$1")
flags=(--define=checked=take --jobs="${JOBS:-4}" --color=no --curses=no)
# One crate for each case, since a build stops at a crate's first error. The other three report all errors on a trial.
bazel build -k "${flags[@]}" //rules:all $(for it in m[0-9]*_refused; do echo "//$it"; done) > "$log" 2>&1
for it in bugs causes goals; do
  bazel run "${flags[@]}" "//${it}_refused:${it}_refused.dev" >> "$log" 2>&1
done
exit 0
