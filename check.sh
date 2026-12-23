#!/usr/bin/env bash
# check.sh: in the toolchain container, prove the changed versions and see that the refused ones are refused.
# With --upstream, also replay the refused cases of Rattle's own that data/refusals.json quotes.
set -euo pipefail
cd "$(dirname "$0")"

test "$(uname -m)" = x86_64
test "$(cat /opt/rattle-revision)" = "$(python3 -c 'import json; print(json.load(open("data/about.json"))["rattle"])')"
test ../rattle/rattle -ef /opt/rattle/rattle
echo "f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0  /opt/rattle/rattle/build/rattle" | sha256sum -c -
export JOBS="${JOBS:-4}"

python3 -m unittest discover tests

(cd cases && bazel build --config=recheck --jobs="$JOBS" --color=no --curses=no //... && bazel shutdown)

bash tools/refused.sh /tmp/refused.log
python3 tools/refused.py /tmp/refused.log
(cd refused && bazel shutdown)

if [[ "${1:-}" == --upstream ]]; then
    cd ../rattle/rattle
    bazel test --define=checked=take --jobs="$JOBS" --color=no --curses=no //compiler/proving/proof-terms/tests/unsupported:unsupported_test
fi
echo "all checks passed"
