#!/usr/bin/env python3
"""Regenerate Round 10 tables from the archived meta bundle (no re-analysis of requests)."""
import csv, io, json, sys, zipfile
from pathlib import Path
here = Path(__file__).resolve().parent
meta = here.parent/'round10'/'results'/'LEC-069'/'round10_LEC-069_meta.zip'
if not meta.exists():
    sys.exit('run10 meta bundle not found: %s' % meta)
with zipfile.ZipFile(meta) as z:
    analysis = json.loads(z.read('analysis.json'))
    summary = list(csv.DictReader(io.StringIO(z.read('summary.csv').decode())))
with (here/'data'/'r10_contrasts.csv').open('w', newline='') as f:
    w = csv.writer(f); w.writerow(['quantity','estimate','low','high'])
    for k in ('burst','closed','get','nginx','equal_hierarchy','single','parent_interaction','headroom_interaction'):
        w.writerow([k, analysis[k][0], analysis[k][1], analysis[k][2]])
    s = analysis['screen']
    w.writerow(['heldout_ratio', s['heldout_ratio'][0], s['heldout_ratio'][1], s['heldout_ratio'][2]])
    for mode, v in s['by_mode_ratio'].items():
        w.writerow(['%s_ratio' % mode, v[0], v[1], v[2]])
    w.writerow(['fixed_period', s['fixed'], '', ''])
    for mode, v in s['by_mode'].items():
        w.writerow(['%s_selected' % mode, v, '', ''])
    w.writerow(['advance', int(s['advance']), '', ''])
with (here/'data'/'r10_runs.csv').open('w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(summary[0])); w.writeheader(); w.writerows(summary)
print('wrote data/r10_contrasts.csv (%d rows), data/r10_runs.csv (%d rows)' % (9 + 3 + 2, len(summary)))
