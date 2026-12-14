#!/bin/bash
# package_raw5b.sh -- build <=25MB raw part zips on the VPS
set -e
cd /root/cpu-quota-study-round5b
DIST=/root/cpu-quota-study-round5b/dist_raw
mkdir -p $DIST; rm -f $DIST/*.zip
pack () {
  local name=$1; shift
  local part=1; local cur=(); local sz=0
  for d in "$@"; do
    local s=$(du -sm "$d" | cut -f1)
    if [ $((sz+s)) -gt 20 ] && [ ${#cur[@]} -gt 0 ]; then
      zip -q -r "$DIST/${name}_part$(printf %02d $part).zip" "${cur[@]}"
      part=$((part+1)); cur=(); sz=0
    fi
    cur+=("$d"); sz=$((sz+s))
  done
  if [ ${#cur[@]} -gt 0 ]; then zip -q -r "$DIST/${name}_part$(printf %02d $part).zip" "${cur[@]}"; fi
}
pack raw_boundary $(ls -d data/raw/b1/r* data/raw/b1/c* 2>/dev/null | sort -V)
pack raw_intervention $(ls -d data/raw/b4/b4_* | sort)
pack raw_validation $(ls -d data/raw/b5/b5_* | sort)
ls -lh $DIST
