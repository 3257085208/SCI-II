#!/usr/bin/env python3
"""figures8a.py -- Page001 (client timeline), Page002 (anomaly), Page003 (decomposition)."""
import csv, os
R='/Users/marknkx/Desktop/论文/SCI-II/round8'; F=os.path.join(R,'figures')
S='Liberation Sans, Arial, Helvetica, sans-serif'
os.makedirs(F,exist_ok=True)
def svg(name,w,h,body,title):
    with open(os.path.join(F,name),'w') as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">\n'%(w,h,w,h))
        f.write('<rect width="100%" height="100%" fill="#fff"/>\n')
        f.write('<text x="12" y="20" font-family="%s" font-size="11" font-weight="700" fill="#111">%s</text>\n'%(S,title))
        f.write(body); f.write('</svg>\n')
    print('wrote',name)
# Page001: cumulative sends vs time (one burst window 5..7s), async vs serial
def load(p, sched):
    rows=[]
    for r in csv.DictReader(open(p)):
        rows.append((int(r[sched]), int(r['send_ns'])))
    t0=rows[0][0]
    return [((a-t0)/1e9,(b-t0)/1e9) for a,b in rows]
a=load(os.path.join(R,'data/pilot/tc/async.csv'),'dispatch_start_ns')
s=load(os.path.join(R,'data/pilot/tc/serial.csv'),'scheduled_ns')
w,h=680,340; l,r,t,b=70,660,50,290
body='<rect x="%d" y="%d" width="%d" height="%d" fill="#fff" stroke="#888"/>\n'%(l,t,r-l,b-t)
def X(v): return l+(min(v,20)/20)*(r-l)
def Y(v): return b-(min(v,20)/20)*(b-t)
for v in (0,5,10,15,20):
    body+='<text x="%d" y="%d" font-family="%s" font-size="8" text-anchor="middle">%d</text>\n'%(X(v),b+14,S,v)
    body+='<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eee"/>\n'%(l,Y(v),r,Y(v))
    body+='<text x="%d" y="%.1f" font-family="%s" font-size="8" text-anchor="end">%d</text>\n'%(l-5,Y(v)+3,S,v)
body+='<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#999" stroke-dasharray="3,3"/>\n'%(X(0),Y(0),X(20),Y(20))
for arr,col in ((a,'#1f4e79'),(s,'#c0504d')):
    pts=[]
    for sa,sd in arr[::max(1,len(arr)//800)]:
        if 0<=sa<=20: pts.append('%.1f,%.1f'%(X(sa),Y(sd)))
    body+='<polyline points="%s" fill="none" stroke="%s" stroke-width="1.2"/>\n'%(' '.join(pts),col)
body+='<text x="%.1f" y="%d" font-family="%s" font-size="10" text-anchor="middle">scheduled time (s)</text>\n'%((l+r)/2,b+32,S)
body+='<text transform="translate(18,%.1f) rotate(-90)" font-family="%s" font-size="10" text-anchor="middle">actual send time (s)</text>\n'%((t+b)/2,S)
body+='<text x="%d" y="%d" font-family="%s" font-size="9" fill="#1f4e79">async 16 conns (75000 sent)</text>\n'%(l+8,t+14,S)
body+='<text x="%d" y="%d" font-family="%s" font-size="9" fill="#c0504d">serial (60000 sent)</text>\n'%(l+8,t+28,S)
svg('Page001_client_timeline.svg',w,h,body,'Scheduled vs actual send time, same burst plan (grey = perfect schedule)')
# Page002: d1_01T0 dispatch over request index
rows=list(csv.DictReader(open(os.path.join(R,'data/historical/d1_01/t0/requests.csv'))))
rows.sort(key=lambda r:int(r['scheduled_ns']))
t0=int(rows[0]['scheduled_ns'])
pts=[]
for i,r in enumerate(rows):
    if i%20: continue
    pts.append(((int(r['scheduled_ns'])-t0)/1e9,(int(r['send_ns'])-int(r['scheduled_ns']))/1e9))
w,h=680,320; l,r,t,b=70,660,50,270
body='<rect x="%d" y="%d" width="%d" height="%d" fill="#fff" stroke="#888"/>\n'%(l,t,r-l,b-t)
def X2(v): return l+(min(v,35)/35)*(r-l)
def Y2(v): return b-(min(v,1.3)/1.3)*(b-t)
for v in (0,0.5,1.0):
    body+='<text x="%d" y="%.1f" font-family="%s" font-size="8" text-anchor="end">%.1f</text>\n'%(l-5,Y2(v)+3,S,v)
for v in (0,10,20,30):
    body+='<text x="%.1f" y="%d" font-family="%s" font-size="8" text-anchor="middle">%d</text>\n'%(X2(v),b+14,S,v)
pts2=' '.join('%.1f,%.1f'%(X2(x),Y2(y)) for x,y in pts if x<=35)
body+='<polyline points="%s" fill="none" stroke="#1f4e79" stroke-width="1.2"/>\n'%pts2
body+='<text x="%.1f" y="%d" font-family="%s" font-size="10" text-anchor="middle">scheduled time (s)</text>\n'%((l+r)/2,b+32,S)
body+='<text transform="translate(18,%.1f) rotate(-90)" font-family="%s" font-size="10" text-anchor="middle">dispatch backlog (s)</text>\n'%((t+b)/2,S)
svg('Page002_anomaly.svg',w,h,body,'d1_01T0 dispatch backlog: serial client falls behind by up to 1.2 s')
# Page003: decomposition bars (R7 D1 vs R8 F1 placeholder values from analysis)
w,h=560,300; l,t=120,54; rows=[('Round 7 D1 total',-38.0,-140.6,15.2),('  dispatch',-38.1,-140.6,15.2),('  response',0.1,-0.0,0.2),
                                 ('Round 8 F1 total',21.1,13.5,26.8),('  dispatch',0.0,0.0,0.0),('  response',21.1,13.5,26.8)]
body='<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#333"/>\n'%(l+ (0-(-60))/(60-(-60))*(520-l),t,l+(0-(-60))/(60-(-60))*(520-l),t+len(rows)*32)
def X3(v): return l+(v+60)/120*(520-l)
for i,(name,pt,lo,hi) in enumerate(rows):
    y=t+i*32+16
    body+='<text x="%d" y="%.1f" font-family="%s" font-size="9" text-anchor="end">%s</text>\n'%(l-8,y+3,S,name)
    body+='<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#333"/>\n'%(X3(lo),y,X3(hi),y)
    body+='<circle cx="%.1f" cy="%.1f" r="3" fill="#1f4e79"/>\n'%(X3(pt),y)
for v in (-60,-30,0,30,60):
    body+='<text x="%.1f" y="%d" font-family="%s" font-size="8" text-anchor="middle">%d</text>\n'%(X3(v),t+len(rows)*32+14,S,v)
svg('Page003_decomposition.svg',w,h,body,'Delta p99 (ms) by latency component: Round 7 D1 vs Round 8 F1')
