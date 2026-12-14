#!/usr/bin/env python3
"""figures8c.py -- Page006 closed-loop p99 by concurrency, Page007 forest."""
import json, os
R='/Users/marknkx/Desktop/论文/SCI-II/round8'; F=os.path.join(R,'figures')
S='Liberation Sans, Arial, Helvetica, sans-serif'
def svg(name,w,h,body,title):
    with open(os.path.join(F,name),'w') as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">\n'%(w,h,w,h))
        f.write('<rect width="100%" height="100%" fill="#fff"/>\n')
        f.write('<text x="12" y="20" font-family="%s" font-size="11" font-weight="700" fill="#111">%s</text>\n'%(S,title))
        f.write(body); f.write('</svg>\n')
    print('wrote',name)
# Page006
conc=[]
for c in (1,4,16,32):
    p=os.path.join(R,'data/f3c%d_paired.json'%c)
    if os.path.exists(p):
        d=json.load(open(p)); conc.append((c,d))
if conc:
    w,h=560,320; l,r,t,b=70,530,54,270
    body='<rect x="%d" y="%d" width="%d" height="%d" fill="#fff" stroke="#888"/>\n'%(l,t,r-l,b-t)
    mx=max(max(d['p99_ratio_ci'][1],1.5) for _,d in conc)
    def X3(v): return l+(v-0.8)/(mx-0.8)*(r-l)
    for i,(c,d) in enumerate(conc):
        x=X3(d['p99_ratio_mean']); y=t+40+i*50
        body+='<text x="%d" y="%.1f" font-family="%s" font-size="9" text-anchor="end">conc %d</text>\n'%(l-8,y+3,S,c)
        body+='<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#333"/>\n'%(X3(d['p99_ratio_ci'][0]),y,X3(d['p99_ratio_ci'][1]),y)
        body+='<circle cx="%.1f" cy="%.1f" r="3.4" fill="#1f4e79"/>\n'%(x,y)
        body+='<text x="%.1f" y="%.1f" font-family="%s" font-size="8">%.2f</text>\n'%(X3(d['p99_ratio_ci'][1])+4,y+3,S,d['p99_ratio_mean'])
    body+='<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#c00" stroke-dasharray="3,3"/>\n'%(X3(1.0),t,X3(1.0),b)
    for v in (0.8,1.0,1.2,1.4):
        if v<=mx: body+='<text x="%.1f" y="%d" font-family="%s" font-size="8" text-anchor="middle">%.1f</text>\n'%(X3(v),b+14,S,v)
    body+='<text x="%.1f" y="%d" font-family="%s" font-size="10" text-anchor="middle">p99 ratio T6/T0 (closed loop)</text>\n'%((l+r)/2,b+32,S)
    svg('Page006_closed_concurrency.svg',w,h,body,'Closed-loop p99 ratio by concurrency (dashed = no effect)')
# Page007 forest
items=[]
f1=os.path.join(R,'data/f1_paired.json'); f2=os.path.join(R,'data/f2_paired.json')
if os.path.exists(f1):
    d=json.load(open(f1)); items.append(('async burst (F1)',d['p99_ratio_mean'],d['p99_ratio_ci'][0],d['p99_ratio_ci'][1]))
if os.path.exists(f2):
    d=json.load(open(f2)); items.append(('serial burst (F2)',d['p99_ratio_mean'],d['p99_ratio_ci'][0],d['p99_ratio_ci'][1]))
for c,dd in conc: items.append(('closed conc %d'%c, dd['p99_ratio_mean'], dd['p99_ratio_ci'][0], dd['p99_ratio_ci'][1]))
if items:
    w,h=620,80+len(items)*40; l,r,t=170,580,54
    body=''
    lo=min(0.8,min(i[2] for i in items)-0.05); hi=max(1.2,max(i[3] for i in items)+0.05)
    def X4(v): return l+(v-lo)/(hi-lo)*(r-l)
    body+='<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#c00" stroke-dasharray="3,3"/>\n'%(X4(1.0),t,X4(1.0),t+len(items)*40)
    for i,(name,pt,a,b_) in enumerate(items):
        y=t+i*40+20
        body+='<text x="%d" y="%.1f" font-family="%s" font-size="9" text-anchor="end">%s</text>\n'%(l-8,y+3,S,name)
        body+='<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#333"/>\n'%(X4(a),y,X4(b_),y)
        body+='<circle cx="%.1f" cy="%.1f" r="3.2" fill="#1f4e79"/>\n'%(X4(pt),y)
    for v in (0.8,0.9,1.0,1.1,1.2,1.3,1.4):
        if lo<=v<=hi: body+='<text x="%.1f" y="%d" font-family="%s" font-size="8" text-anchor="middle">%.1f</text>\n'%(X4(v),t+len(items)*40+14,S,v)
    svg('Page007_forest.svg',w,h,body,'p99 ratio T6/T0 across clients and concurrency')
