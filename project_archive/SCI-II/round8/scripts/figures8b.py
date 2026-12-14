#!/usr/bin/env python3
"""figures8b.py -- Page004 ECDF, Page008 throughput, Page009 throttle-latency."""
import csv, json, os, statistics
R='/Users/marknkx/Desktop/论文/SCI-II/round8'; F=os.path.join(R,'figures')
S='Liberation Sans, Arial, Helvetica, sans-serif'
def svg(name,w,h,body,title):
    with open(os.path.join(F,name),'w') as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">\n'%(w,h,w,h))
        f.write('<rect width="100%" height="100%" fill="#fff"/>\n')
        f.write('<text x="12" y="20" font-family="%s" font-size="11" font-weight="700" fill="#111">%s</text>\n'%(S,title))
        f.write(body); f.write('</svg>\n')
    print('wrote',name)
def lat(p):
    out=[]
    for r in csv.DictReader(open(p)):
        out.append((int(r['done_ns'])-int(r['send_ns']))/1e6)
    return sorted(out)
t0=lat(os.path.join(R,'data/ecdf/f1_t0.csv')); t6=lat(os.path.join(R,'data/ecdf/f1_t6.csv'))
w,h=640,340; l,r,t,b=64,620,50,290
body='<rect x="%d" y="%d" width="%d" height="%d" fill="#fff" stroke="#888"/>\n'%(l,t,r-l,b-t)
def X(v): return l+(min(v,200)/200)*(r-l)
def Y(f): return b-f*(b-t)
for f in (0,0.25,0.5,0.75,1.0):
    body+='<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eee"/>\n'%(l,Y(f),r,Y(f))
    body+='<text x="%d" y="%.1f" font-family="%s" font-size="8" text-anchor="end">%.2f</text>\n'%(l-5,Y(f)+3,S,f)
for v in (0,50,100,150,200):
    body+='<text x="%.1f" y="%d" font-family="%s" font-size="8" text-anchor="middle">%d</text>\n'%(X(v),b+14,S,v)
for arr,col in ((t0,'#1f4e79'),(t6,'#c0504d')):
    n=len(arr); pts=[]
    for i in range(0,n,max(1,n//700)):
        pts.append('%.1f,%.1f'%(X(arr[i]),Y((i+1)/n)))
    body+='<polyline points="%s" fill="none" stroke="%s" stroke-width="1.4"/>\n'%(' '.join(pts),col)
body+='<text x="%d" y="%d" font-family="%s" font-size="9" fill="#1f4e79">T0</text>\n'%(l+8,t+14,S)
body+='<text x="%d" y="%d" font-family="%s" font-size="9" fill="#c0504d">T6</text>\n'%(l+34,t+14,S)
body+='<text x="%.1f" y="%d" font-family="%s" font-size="10" text-anchor="middle">response time (ms)</text>\n'%((l+r)/2,b+32,S)
svg('Page004_ecdf.svg',w,h,body,'Async burst response-time ECDF (F1 block 00, 105k requests each)')
# Page008 throughput
rows=list(csv.DictReader(open(os.path.join(R,'data/f1.csv'))))
by={}
for r in rows: by.setdefault(r['case'],[]).append(float(r['rps']))
w,h=520,300; l,t=110,54
vals=[('T0',statistics.mean(by['T0'])),('T6',statistics.mean(by['T6']))]
mx=max(v for _,v in vals)*1.1
body=''
for i,(k,v) in enumerate(vals):
    y=t+i*80
    body+='<text x="%d" y="%.1f" font-family="%s" font-size="10" text-anchor="end">%s</text>\n'%(l-8,y+20,S,k)
    body+='<rect x="%d" y="%.1f" width="%.1f" height="34" fill="%s"/>\n'%(l,y,(v/mx)*(480-l),'#1f4e79' if k=='T0' else '#c0504d')
    body+='<text x="%.1f" y="%.1f" font-family="%s" font-size="9">%.1f rps</text>\n'%(l+(v/mx)*(480-l)+6,y+22,S,v)
body+='<text x="%.1f" y="%d" font-family="%s" font-size="10" text-anchor="middle">achieved requests/s (measurement window)</text>\n'%((l+480)/2,t+190,S)
svg('Page008_throughput.svg',w,h,body,'Achieved throughput: T0 vs T6 (F1, 40 blocks)')
# Page009 throttle vs p99
w,h=560,320; l,r,t,b=64,530,50,270
body='<rect x="%d" y="%d" width="%d" height="%d" fill="#fff" stroke="#888"/>\n'%(l,t,r-l,b-t)
xs=[float(x['child_thr']) for x in rows]; ys=[float(x['resp_p99']) for x in rows]; cs=[x['case'] for x in rows]
mx=max(xs)*1.1; my=max(ys)*1.1
for x,y,c in zip(xs,ys,cs):
    cx=l+(x/mx)*(r-l); cy=b-(y/my)*(b-t)
    body+='<circle cx="%.1f" cy="%.1f" r="2.6" fill="%s" fill-opacity="0.7"/>\n'%(cx,cy,'#1f4e79' if c=='T0' else '#c0504d')
body+='<text x="%.1f" y="%d" font-family="%s" font-size="10" text-anchor="middle">child throttled periods / 30 s</text>\n'%((l+r)/2,b+32,S)
body+='<text transform="translate(18,%.1f) rotate(-90)" font-family="%s" font-size="10" text-anchor="middle">response p99 (ms)</text>\n'%((t+b)/2,S)
svg('Page009_throttle_latency.svg',w,h,body,'Throttle events vs response p99 (F1, blue=T0, red=T6)')
