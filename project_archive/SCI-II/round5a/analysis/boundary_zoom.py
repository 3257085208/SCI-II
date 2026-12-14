import csv
rows = [r for r in csv.DictReader(open('data/historical/round4_reanalysis.csv')) if r['delta_phase'] != '']
for c in ('A_50','B_51','C_50p5','D_52','E_55'):
    sel = [r for r in rows if r['case']==c and 22 <= float(r['delta_phase']) <= 33]
    sel.sort(key=lambda r: float(r['delta_phase']))
    print('==', c, len(sel))
    for r in sel:
        print('  %s phi %6.2f rate %6.2f max %6.2f y %s' % (r['run_id'], float(r['delta_phase']), float(r['rate35']), float(r['max_ms']), r['y']))
print('== A group all phases with y=1 or rate>0')
for r in rows:
    if r['case']=='A_50' and float(r['rate35'])>0:
        print('  ', r['run_id'], r['delta_phase'], r['rate35'], r['max_ms'])