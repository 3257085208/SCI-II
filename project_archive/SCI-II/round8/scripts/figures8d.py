#!/usr/bin/env python3
"""figures8d.py -- Page005 client interaction, Page010 arrival patterns."""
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
a=json.load(open(os.path.join(R,'data/f1_paired.json')))
b=json.load(open(os.path.join(R,'data/f2_paired.json')))
# Page005: two ratios with CI
w,h=560,260; l,r,t=150,520,60
items=[('async (F1)',a['p99_ratio_mean'],a['p99_ratio_ci'][0],a['p99_ratio_ci'][1],'#1f4e79'),
       ('serial (F2)',b['p99_ratio_mean'],b['p99_ratio_ci'][0],b['p99_ratio_ci'][1],'#c0504d')]
lo=min(i[2] for i in items)-0.05; hi=max(i[3] for i in items)+0.05
body=''
def X(v): return l+(v-lo)/(hi-lo)*(r-l)
body+='<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#c00" stroke-dasharray="3,3"/>\n'%(X(1.0),t,X(1.0),t+2*60)
for i,(name,pt,a1,b1,col) in enumerate(items):
    y=t+i*60+20
    body+='<text x="%d" y="%.1f" font-family="%s" font-size="10" text-anchor="end">%s</text>\n'%(l-8,y+3,S,name)
    body+='<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#333" stroke-width="1.2"/>\n'%(X(a1),y,X(b1),y)
    body+='<circle cx="%.1f" cy="%.1f" r="4" fill="%s"/>\n'%(X(pt),y,col)
    body+='<text x="%.1f" y="%.1f" font-family="%s" font-size="9">%.3f</text>\n'%(X(b1)+5,y+3,S,pt)
for v in (0.9,1.0,1.1,1.2,1.3,1.4,1.5):
    if lo<=v<=hi: body+='<text x="%.1f" y="%d" font-family="%s" font-size="8" text-anchor="middle">%.1f</text>\n'%(X(v),t+140,S,v)
svg('Page005_client_interaction.svg',w,h,body,'Same plan, two clients: p99 ratio T6/T0 (dashed = 1)')
# Page010: three load shapes
c16=json.load(open(os.path.join(R,'data/f3c16_paired.json')))
f4=json.load(open(os.path.join(R,'data/f4_paired.json')))
c32=json.load(open(os.path.join(R,'data/f3c32_paired.json')))
shapes=[('burst open-loop',a['p99_ratio_mean'],a['p99_ratio_ci'],'#1f4e79'),
        ('poisson open-loop',f4['p99_ratio_mean'],f4['p99_ratio_ci'],'#4f81bd'),
        ('closed conc 16',c16['p99_ratio_mean'],c16['p99_ratio_ci'],'#9aa7b4'),
        ('closed conc 32',c32['p99_ratio_mean'],c32['p99_ratio_ci'],'#c9d6e3')]
w,h=620,300; l,r,t,b=150,600,60,240
lo=min(x[2][0] for x in shapes)-0.05; hi=max(x[2][1] for x in shapes)+0.05
body=''
def X2(v): return l+(v-lo)/(hi-lo)*(r-l)
body+='<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#c00" stroke-dasharray="3,3"/>\n'%(X2(1.0),t,X2(1.0),b)
for i,(name,pt,ci,col) in enumerate(shapes):
    y=t+i*42+16
    body+='<text x="%d" y="%.1f" font-family="%s" font-size="9" text-anchor="end">%s</text>\n'%(l-8,y+3,S,name)
    body+='<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#333"/>\n'%(X2(ci[0]),y,X2(ci[1]),y)
    body+='<circle cx="%.1f" cy="%.1f" r="4" fill="%s"/>\n'%(X2(pt),y,col)
    body+='<text x="%.1f" y="%.1f" font-family="%s" font-size="8">%.2f</text>\n'%(X2(ci[1])+4,y+3,S,pt)
for v in (0.4,0.6,0.8,1.0,1.2,1.4):
    if lo<=v<=hi: body+='<text x="%.1f" y="%d" font-family="%s" font-size="8" text-anchor="middle">%.1f</text>\n'%(X2(v),b+14,S,v)
svg('Page010_arrival_shapes.svg',w,h,body,'p99 ratio T6/T0 by load shape (dashed = 1)')
