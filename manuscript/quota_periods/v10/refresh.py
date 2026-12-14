from pathlib import Path
import pandas as pd
from window import records
old=pd.read_csv('../formal/requests_summary.csv')
new=pd.DataFrame(row for p in sorted(Path('../evidence/round8/raw/058').glob('raw_replication2*.zip')) for row in records(p))
assert len(new)==28 and (new.invalid==0).all() and (new.formal==90000).all()
d=pd.concat([old,new],ignore_index=True).sort_values('run')
assert len(d)==160 and d.run.is_unique
d.to_csv('data/formal.csv',index=False)
