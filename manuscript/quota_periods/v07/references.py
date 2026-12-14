"""Local evidence check only. This does not query publisher metadata."""
from pathlib import Path
import csv,json,re
src=Path('../../../project_archive')
refs={r['doi'].lower():r for r in csv.DictReader((src/'SCI-II/literature_review/03_verified_references.csv').open())}
abstracts=json.loads((src/'lit_abstracts.json').read_text())
text='\n'.join(p.read_text() for p in Path('.').glob('*.tex'))
items=dict(re.findall(r'\\bibitem\{(.*?)\} (.*)',text))
keys={key for group in re.findall(r'\\cite\{(.*?)\}',text) for key in group.split(',')}
assert keys==set(items)
def norm(s):return re.sub('[^a-z0-9]','',s.lower())
with open('data/citations.csv','w') as f:
 w=csv.writer(f,lineterminator='\n')
 w.writerow(['key','doi','local_id','title_match','year_match','abstract_excerpt'])
 for key,s in sorted(items.items()):
  doi=next(iter(re.findall('doi.org/([^}]+)',s)),'').lower()
  r=refs.get(doi) if doi else None
  w.writerow([key,doi,r['id'] if r else '',norm(r['title']) in norm(s) if r else '',r['year'] in s if r else '',bool(abstracts.get(doi,{}).get('abstract'))])
