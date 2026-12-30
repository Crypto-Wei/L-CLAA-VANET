#!/bin/bash
set -euo pipefail
dest=${1:?Pass a NEW results directory}
test ! -e "$dest"
mkdir "$dest"
for i in 1 2 3; do
  date -u +%FT%TZ | tee "$dest/start-$i.txt"
  ./study full "$i" "$dest/group-$i" 2>&1 | tee "$dest/log-$i.txt"
  date -u +%FT%TZ | tee "$dest/end-$i.txt"
done
