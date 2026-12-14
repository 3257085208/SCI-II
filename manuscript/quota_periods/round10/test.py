from analyze import analyze,design
from run import receive,payload,aio
from pathlib import Path
import csv
rows=design()
with Path('plan.csv').open() as f:assert list(csv.DictReader(f))==[{k:str(v) for k,v in r.items()} for r in rows]
for i in range(0,400,40):
    seq=[(p['work'],p['case']) for p in rows[i:i+40]]
    assert len(set(seq))==20 and seq[:20]==seq[20:][::-1]
for i,r in enumerate(rows):r.update(origin=i,p99=1.,rps=3000.)
assert not analyze(rows)['screen']['advance']
for r in rows:
    if (r['work'],r['case']) in [('burst','H50'),('closed','H5')]:r['p99']=.5
assert analyze(rows)['screen']['advance']
for r in rows:
    if r['work']=='burst' and r['case']=='H50' and r['block']>=10:r['rps']=2400
assert not analyze(rows)['screen']['advance']
async def invalid():
    for w,buf in [('get',b'$1024\r\n'+payload[:-1]),('nginx',b'HTTP/1.1 200 OK\r\nContent-Length: 1024\r\n\r\n'+b'z'*1024)]:
        reader=aio.StreamReader();reader.feed_data(buf);reader.feed_eof()
        try:await receive(reader,w)
        except (aio.IncompleteReadError,ValueError):continue
        raise AssertionError(w)
aio.run(invalid())
print('PASS: plan, reversed pairs, no gain, opposite winners, throughput veto, malformed GET and HTTP')
