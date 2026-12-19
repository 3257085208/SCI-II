import hashlib,json,datetime
from pathlib import Path
R=Path('.')
files=sorted([p for p in [*Path('protocols').glob('*.md'),*Path('harness').glob('*.py'),*Path('freeze').glob('*plan.json'),Path('freeze/random_table.csv'),Path('freeze/ANALYSIS_SPEC_B.json')] if p.is_file()])
rows=[]
for p in files:
 b=p.read_bytes(); rows.append({'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
with open('KIT_B.sha256','w') as f:
 for r in rows: f.write(r['sha256']+'  '+r['path']+'\n')
obj={'phase':'B_freezed','utc':datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),'baseline':'c92a6e44ee766c2462baff4709ac110245e6b4b0','random_table_sha256':hashlib.sha256(Path('freeze/random_table.csv').read_bytes()).hexdigest(),'b1_items':len(json.load(open('freeze/b1_aa_plan.json'))),'b2_items':len(json.load(open('freeze/b2_monitor_plan.json'))),'b3_items':len(json.load(open('freeze/b3_switch_plan.json'))),'files':rows}
Path('FREEZE_B.json').write_text(json.dumps(obj,indent=2)+'\n')
print('kit files',len(rows),'utc',obj['utc'])
