#!/bin/bash
# Runs every tests/*.py, two at a time, and writes "name exit-code seconds" lines to /tmp/suite/results.txt
# (output of each test in /tmp/suite/NAME.out). Needs: /usr/bin/chromium, and a local server for some tests:
#   (cd <repo> && python3 -m http.server 8765 &)
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
mkdir -p /tmp/suite; rm -f /tmp/suite/results.txt
run(){ f=$1; n=$(basename "$f" .py); s=$(date +%s); timeout 400 python3 "$f" >/tmp/suite/$n.out 2>&1; echo "$n $? $(( $(date +%s)-s ))" >> /tmp/suite/results.txt; }
export -f run
# helper_scripts.txt lists files that other tests load; they are not tests themselves, and most fail when run on their own (old screens)
ls tests/*.py | grep -vFf <(sed 's|^|tests/|;s|$|.py|' tests/helper_scripts.txt) | xargs -P 2 -I{} bash -c 'run {}'
echo DONE >> /tmp/suite/results.txt
