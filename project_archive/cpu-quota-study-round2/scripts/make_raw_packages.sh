#!/bin/bash
# make_raw_packages.sh -- split round-2 raw data into independent <=25MB zips.
set -eu
cd /root/cpu-quota-study-round2
D=packages
mkdir -p $D
rm -f $D/raw_*.zip
zipg() { local name=$1; shift; zip -r -q "$D/$name" "$@"; printf '%-30s %s\n' "$name" "$(du -h $D/$name | cut -f1)"; }

P=data/raw/p8_screen
zipg raw_phase8_part01.zip $P/plan_executed.json $P/summary.json $P/controller.log $P/r00[0-3][0-9] $P/r004[0-4]
zipg raw_phase8_part02.zip $P/r004[5-9] $P/r005[0-9] $P/r006[0-9] $P/r007[0-9] $P/r008[0-9]

Q=data/raw/p9_sweep
zipg raw_phase9_part01.zip $Q/plan_executed.json $Q/summary.json $Q/controller.log $Q/r00[0-2][0-9]
zipg raw_phase9_part02.zip $Q/r003[0-9] $Q/r004[0-9] $Q/r005[0-9]

zipg raw_phase10_periods.zip data/raw/p10_periods
zipg raw_phase10_quotas.zip data/raw/p10_quotas
zipg raw_phase10_layers.zip data/raw/p10_layers
zipg raw_phase10_long.zip data/raw/p10_long
zipg raw_phase11_app.zip data/raw/p11_app data/raw/p11b_app data/raw/smoke1
zipg raw_traces.zip traces

( cd $D && shasum -a 256 raw_*.zip > SHA256SUMS.txt )
{ echo 'path,bytes,sha256'; find data/raw traces -type f | sort | while read -r f; do printf '%s,%s,%s\n' "$f" "$(stat -c%s "$f")" "$(sha256sum "$f" | cut -d' ' -f1)"; done; } > data/MANIFEST.csv
cp data/MANIFEST.csv $D/
ls -lh $D
echo "manifest rows: $(($(wc -l < data/MANIFEST.csv) - 1))"
