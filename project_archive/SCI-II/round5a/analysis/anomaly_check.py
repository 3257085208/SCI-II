import csv
rows = list(csv.DictReader(open('data/historical/round4_reanalysis.csv')))
miss = ['r043','r056','r089','r110','r125','r150','r194','r259','r066']
print('id batch case phi boot_sd n_p n_c samples dur util n35 rate max steal migr warm_max')
for r in rows:
    if r['run_id'] in miss:
        print(' '.join([r['run_id'], r['batch'], r['case'], r['delta_phase'], r['delta_boot_sd'], r['n_events_p'], r['n_events_c'], r['samples'], r['duration_s'], r['util'], r['n35'], r['rate35'], r['max_ms'], str(r['steal']), str(r['migrations']), r['warm_max_ms']]))
print()
import statistics
sd = [float(r['delta_boot_sd']) for r in rows if r['delta_boot_sd']]
print('bootstrap sd: n %d median %.3f p90 %.3f max %.3f' % (len(sd), statistics.median(sd), sorted(sd)[int(0.9*len(sd))], max(sd)))
dur = [float(r['duration_s']) for r in rows if r['duration_s']]
print('duration: min %.3f max %.3f' % (min(dur), max(dur)))
ne = [int(r['n_events_p']) for r in rows if r['n_events_p']]
print('parent events: min %d median %d max %d' % (min(ne), statistics.median(ne), max(ne)))