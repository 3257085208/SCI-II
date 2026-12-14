"""Cross-check local records only, without relying on an external index."""
import csv,json,re,sys
from pathlib import Path
src=Path('../../../project_archive')
def read(path):
 with path.open() as f:return list(csv.DictReader(f))
base=read(src/'SCI-II/literature_review/03_verified_references.csv')
audit=read(Path(sys.argv[1]) if len(sys.argv)>1 else Path('../novelty_audit/02_literature.csv'))
abstracts=json.loads((Path(sys.argv[2]) if len(sys.argv)>2 else src/'lit_abstracts.json').read_text())
def contents(p):
 return re.sub(r'\\input\{([^}]+)\}',lambda m:contents(Path(m[1]+'.tex')),p.read_text())
s=contents(Path('paper.tex'))
items=dict(re.findall(r'\\bibitem\{(.*?)\} (.*)',s))
keys={key for group in re.findall(r'\\cite\{(.*?)\}',s) for key in group.split(',')}
assert keys==set(items) and len(items)==14
def norm(s):return re.sub('[^a-z0-9]','',s.lower())
with open('data/citations.csv','w') as f:
 w=csv.writer(f,lineterminator='\n')
 w.writerow(['key','doi','local_id','title_match','year_match','local_abstract_or_excerpt'])
 for key,s in sorted(items.items()):
  doi=next(iter(re.findall('doi.org/([^}]+)',s)),'').lower()
  if 'arxiv.org/abs/2212.12180' in s:doi='10.48550/arxiv.2212.12180'
  matches=[r for r in base+audit if doi and r['doi'].lower()==doi]
  if key=='issue':matches=[r for r in audit if r['id']=='L28' and r['url'] in s]
  a=matches[0] if matches else None
  w.writerow([key,doi,' '.join(r['id'] for r in matches),norm(a['title']) in norm(s) if a and doi else '',str(a['year']) in s if a else '',bool(abstracts.get(doi,{}).get('abstract') or any(r.get('abstract') for r in matches if doi))])
