#!/usr/bin/env python3
"""figures_r7b.py -- forest, ECDF, cross-platform."""
import csv, os, statistics
R7='/Users/marknkx/Desktop/论文/SCI-II/round7'; F=os.path.join(R7,'figures')
S='Liberation Sans, Arial, Helvetica, sans-serif'
def svg(name,w,h,body,title):
    with open(os.path.join(F,name),'w') as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">\n'%(w,h,w,h))
        f.write('<rect width="100%" height="100%" fill="#fff"/>\n')
        f.write('<text x="12" y="20" font-family="%s" font-size="11" font-weight="700" fill="#111">%s</text>\n'%(S,title))
        f.write(body); f.write('</svg>\n')
    print('wrote',name)
# Page005 forest
data=[('C1-a T6/T0',1.0214,1.0076,None),('D3 K1 T6/T0',0.999,0.989,1.008),('D3 K2 T6/T0',1.022,0.998,1.045),
      ('D3 K3 T6/T0',1.017,0.997,1.038),('D4 P40 mit/base',0.989,0.979,0.998),('D4 P60 mit/base',1.006,0.994,1.019),
      ('D2 closed T6/T0',0.9917,0.9766,1.0067)]
w,h=620,300; l,r,t=150,560,44; rowh=30
body='<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#c00" stroke-dasharray="3,3"/>\n'%(l+ (0.98-0.95)/(1.06-0.95)*(r-l),t,l+(0.98-0.95)/(1.06-0.95)*(r-l),t+7*rowh)
body+='<text x="%d" y="%d" font-family="%s" font-size="8" fill="#c00">0.98</text>\n'%(l+(0.98-0.95)/(1.06-0.95)*(r-l)-8,t-4,S)
def X(v): return l+(v-0.95)/(1.06-0.95)*(r-l)
for i,(name,pt,lo,hi) in enumerate(data):
    y=t+i*rowh+rowh/2
    body+='<text x="%d" y="%.1f" font-family="%s" font-size="9" text-anchor="end">%s</text>\n'%(l-8,y+3,S,name)
    if hi: body+='<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#333"/>\n'%(X(lo),y,X(hi),y)
    else: body+='<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#333"/>\n'%(X(lo),y,X(pt),y)
    body+='<circle cx="%.1f" cy="%.1f" r="3" fill="#1f4e79"/>\n'%(X(pt),y)
for v in (0.95,0.98,1.00,1.02,1.04,1.06):
    body+='<text x="%.1f" y="%d" font-family="%s" font-size="8" text-anchor="middle">%.2f</text>\n'%(X(v),t+7*rowh+14,S,v)
svg('Page005_forest.svg',w,h,body,'Throughput ratio with 95% CI (dashed = 0.98 non-inferiority)')
# Page006 ECDF
def lat(p):
    out=[]
    for r in csv.DictReader(open(p)):
        out.append((int(r['done_ns'])-int(r['scheduled_ns']))/1e6)
    return sorted(out)
t0=lat(os.path.join(R7,'data/ecdf/t0.csv')); t6=lat(os.path.join(R7,'data/ecdf/t6.csv'))
w,h=640,360; l,r,t,b=64,620,48,310
body='<rect x="%d" y="%d" width="%d" height="%d" fill="#fff" stroke="#888"/>\n'%(l,t,r-l,b-t)
def Y(f): return b-f*(b-t)
def X2(v): return l+(min(v,150)/150)*(r-l)
for f in (0,0.25,0.5,0.75,1.0):
    body+='<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eee"/>\n'%(l,Y(f),r,Y(f))
    body+='<text x="%d" y="%.1f" font-family="%s" font-size="8" text-anchor="end">%.2f</text>\n'%(l-5,Y(f)+3,S,f)
for v in (0,25,50,75,100,125,150):
    body+='<text x="%.1f" y="%d" font-family="%s" font-size="8" text-anchor="middle">%d</text>\n'%(X2(v),b+14,S,v)
for arr,col in ((t0,'#1f4e79'),(t6,'#c0504d')):
    pts=[]; n=len(arr)
    for i in range(0,n,max(1,n//600)):
        pts.append('%.1f,%.1f'%(X2(arr[i]),Y((i+1)/n)))
    body+='<polyline points="%s" fill="none" stroke="%s" stroke-width="1.4"/>\n'%(' '.join(pts),col)
body+='<text x="%d" y="%d" font-family="%s" font-size="10" text-anchor="middle">latency = done - scheduled (ms)</text>\n'%((l+r)/2,b+32,S)
body+='<text x="%d" y="%d" font-family="%s" font-size="9" fill="#1f4e79">T0</text>\n'%(l+8,t+14,S)
body+='<text x="%d" y="%d" font-family="%s" font-size="9" fill="#c0504d">T6</text>\n'%(l+34,t+14,S)
svg('Page006_redis_ecdf.svg',w,h,body,'Burst open-loop latency ECDF (one representative block)')
# Page010 cross platform
nodes=[('6.18 LEC-005',4.93,9.98),('6.12 LEC-069',4.25,None),('6.12 LEC-058',4.26,None),('6.1 LEC-039',0.025,9.94),('6.1 ARM LEC-018',0.005,9.99)]
w,h=680,340; l,r,t,b=90,650,48,290
body='<rect x="%d" y="%d" width="%d" height="%d" fill="#fff" stroke="#888"/>\n'%(l,t,r-l,b-t)
mx=10.5
for v in (0,2,4,6,8,10):
    y=b-(v/mx)*(b-t)
    body+='<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eee"/>\n'%(l,y,r,y)
    body+='<text x="%d" y="%.1f" font-family="%s" font-size="8" text-anchor="end">%d</text>\n'%(l-5,y+3,S,v)
gw=(r-l)/len(nodes)
for i,(n,a,c) in enumerate(nodes):
    x0=l+i*gw; bw=gw*0.28
    y1=b-(a/mx)*(b-t); body+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#1f4e79"/>\n'%(x0+gw*0.15,y1,bw,b-y1)
    if c:
        y2=b-(c/mx)*(b-t); body+='<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#c0504d"/>\n'%(x0+gw*0.5,y2,bw,b-y2)
    body+='<text x="%.1f" y="%d" font-family="%s" font-size="8" text-anchor="middle">%s</text>\n'%(x0+gw/2,b+14,S,n.split()[0])
    body+='<text x="%.1f" y="%d" font-family="%s" font-size="8" text-anchor="middle">%s</text>\n'%(x0+gw/2,b+24,S,n.split()[1])
body+='<rect x="%d" y="%d" width="9" height="9" fill="#1f4e79"/><text x="%d" y="%d" font-family="%s" font-size="9">T0</text>\n'%(l,t-16,l+13,t-8,S)
body+='<rect x="%d" y="%d" width="9" height="9" fill="#c0504d"/><text x="%d" y="%d" font-family="%s" font-size="9">T7 (parent-only)</text>\n'%(l+40,t-16,l+53,t-8,S)
body+='<text transform="translate(20,%.1f) rotate(-90)" font-family="%s" font-size="10" text-anchor="middle">rate35 (1/s)</text>\n'%((t+b)/2,S)
svg('Page010_cross_platform.svg',w,h,body,'rate35 by platform: T0 vs parent-only (T7)')
