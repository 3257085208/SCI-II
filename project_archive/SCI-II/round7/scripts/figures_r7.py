#!/usr/bin/env python3
"""figures_r7.py -- data-driven figures (SVG)."""
import csv, json, math, os, statistics
R7='/Users/marknkx/Desktop/论文/SCI-II/round7'
F=os.path.join(R7,'figures'); os.makedirs(F,exist_ok=True)
S='Liberation Sans, Arial, Helvetica, sans-serif'
def svg(name,w,h,body,title):
    with open(os.path.join(F,name),'w') as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">\n'%(w,h,w,h))
        f.write('<rect width="100%" height="100%" fill="#fff"/>\n')
        f.write('<text x="12" y="20" font-family="%s" font-size="11" font-weight="700" fill="#111">%s</text>\n'%(S,title))
        f.write(body); f.write('</svg>\n')
    print('wrote',name)
# Page002: phase vs rate35 (E2)
rows=list(csv.DictReader(open(os.path.join(R7,'data/e2/phase_cm.csv'))))
w,h=740,420; l,r,t,b=64,730,48,370
body='<rect x="%d" y="%d" width="%d" height="%d" fill="#fff" stroke="#888"/>\n'%(l,t,r-l,b-t)
body+='<rect x="%d" y="%d" width="%d" height="%d" fill="#eef3f9"/>\n'%(l+(10/50)*(r-l),t,(20/50)*(r-l),b-t)
for v in (0,2,4,6,8,10):
    y=b-(v/10)*(b-t)
    body+='<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eee"/>\n'%(l,y,r,y)
    body+='<text x="%d" y="%.1f" font-family="%s" font-size="9" text-anchor="end">%d</text>\n'%(l-5,y+3,S,v)
for v in (0,10,20,30,40,50):
    x=l+(v/50)*(r-l)
    body+='<text x="%.1f" y="%d" font-family="%s" font-size="9" text-anchor="middle">%d</text>\n'%(x,b+14,S,v)
for row in rows:
    ph=float(row['phase']); rt=float(row['rate35'])
    x=l+(ph/50)*(r-l); y=b-(min(rt,10)/10)*(b-t)
    c='#1f4e79' if row['obs']=='1' else '#9aa7b4'
    body+='<circle cx="%.1f" cy="%.1f" r="2.6" fill="%s" fill-opacity="0.75"/>\n'%(x,y,c)
body+='<text x="%.1f" y="%d" font-family="%s" font-size="10" text-anchor="middle">phase delta (ms)</text>\n'%((l+r)/2,b+34,S)
body+='<text transform="translate(16,%.1f) rotate(-90)" font-family="%s" font-size="10" text-anchor="middle">rate35 (1/s)</text>\n'%((t+b)/2,S)
svg('Page002_phase_risk.svg',w,h,body,'Phase vs long-stall rate (LEC-005, n=200; band = frozen rule 10-30 ms)')
# Page004: quota x period heatmap (E3b)
rows=list(csv.DictReader(open(os.path.join(R7,'data/quota_period_matrix.csv'))))
agg={}
for r in rows:
    k=(int(r['parent_pct']),int(r['child_period_ms']))
    agg.setdefault(k,[]).append(float(r['rate35']))
w,h=560,320; l,t=90,56; cw,ch=90,48
body=''
for (p,per),v in sorted(agg.items()):
    m=statistics.mean(v)
    i=[30,40,50,60,70].index(p); j=[5,10,25,50].index(per)
    x=l+j*cw; y=t+i*ch
    shade='#1f4e79' if m>5 else ('#6b8fb5' if m>1 else ('#c9d6e3' if m>0.1 else '#f2f5f8'))
    body+='<rect x="%d" y="%d" width="%d" height="%d" fill="%s" stroke="#fff"/>\n'%(x,y,cw,ch,shade)
    body+='<text x="%d" y="%d" font-family="%s" font-size="9" text-anchor="middle" fill="%s">%.2f</text>\n'%(x+cw/2,y+ch/2+3,S,'#fff' if m>1 else '#222',m)
for j,per in enumerate([5,10,25,50]):
    body+='<text x="%d" y="%d" font-family="%s" font-size="9" text-anchor="middle">%d</text>\n'%(l+j*cw+cw/2,t-8,S,per)
for i,p in enumerate([30,40,50,60,70]):
    body+='<text x="%d" y="%d" font-family="%s" font-size="9" text-anchor="end">%d%%</text>\n'%(l-8,t+i*ch+ch/2+3,S,p)
body+='<text x="%d" y="%d" font-family="%s" font-size="10" text-anchor="middle">child period (ms)</text>\n'%(l+2*cw,t+5*ch+26,S)
body+='<text transform="translate(24,%d) rotate(-90)" font-family="%s" font-size="10" text-anchor="middle">parent quota</text>\n'%(t+2.5*ch,S)
svg('Page004_quota_period_heatmap.svg',w,h,body,'rate35 by parent quota and child period (LEC-018, 6 reps)')
