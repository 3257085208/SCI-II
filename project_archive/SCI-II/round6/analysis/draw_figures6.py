#!/usr/bin/env python3
"""draw_figures6.py -- Fig1 (5B corrected) and Fig2 (C1-a), SVG with editable text."""
import csv, json, os
R6='/Users/marknkx/Desktop/论文/SCI-II/round6'
FIG=os.path.join(R6,'figures'); os.makedirs(FIG,exist_ok=True)
SANS='Liberation Sans, Arial, Helvetica, sans-serif'
class C:
    def __init__(s,t,w=720,h=430):
        s.w,s.h=w,h; s.l,s.r,s.t,s.b=80,w-24,56,h-70; s.pw,s.ph=s.r-s.l,s.b-s.t
        s.g=['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'%(w,h,w,h),
             '<rect width="100%" height="100%" fill="#fff"/>',
             '<text x="16" y="26" font-family="%s" font-size="13" font-weight="700" fill="#111">%s</text>'%(SANS,t)]
    def ax(s,x0,x1,y0,y1,xl,yl,xt,yt):
        s.x0,s.x1,s.y0,s.y1=x0,x1,y0,y1
        s.g.append('<rect x="%d" y="%d" width="%d" height="%d" fill="#fff" stroke="#888"/>'%(s.l,s.t,s.pw,s.ph))
        for v in yt:
            y=s.b-(v-y0)/(y1-y0)*s.ph
            s.g.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eee"/>'%(s.l,y,s.r,y))
            s.g.append('<text x="%d" y="%.1f" font-family="%s" font-size="9" text-anchor="end" fill="#333">%s</text>'%(s.l-6,y+3,SANS,v))
        s.g.append('<text x="%.1f" y="%d" font-family="%s" font-size="10" text-anchor="middle" fill="#222">%s</text>'%((s.l+s.r)/2,s.h-30,SANS,xl))
        s.g.append('<text transform="translate(20,%.1f) rotate(-90)" font-family="%s" font-size="10" text-anchor="middle" fill="#222">%s</text>'%((s.t+s.b)/2,SANS,yl))
    def bar(s,i,v,col,label,note=None):
        n=6; w=s.pw/n; x=s.l+i*w+w*0.2
        y0=s.b-(0-s.y0)/(s.y1-s.y0)*s.ph; y1=s.b-(v-s.y0)/(s.y1-s.y0)*s.ph
        s.g.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>'%(x,y1,w*0.6,max(1,y0-y1),col))
        s.g.append('<text x="%.1f" y="%d" font-family="%s" font-size="9" text-anchor="middle" fill="#333">%s</text>'%(x+w*0.3,s.b+14,SANS,label))
        if note: s.g.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="8" text-anchor="middle" fill="#666">%s</text>'%(x+w*0.3,y1-5,SANS,note))
    def sv(s,n):
        s.g.append('</svg>'); open(os.path.join(FIG,n),'w').write('\n'.join(s.g)); print('wrote',n)

# Fig1: 5B corrected
by={r['case']:r for r in csv.DictReader(open('/Users/marknkx/Desktop/论文/SCI-II/round5b/data/processed/b4_by_case.csv'))}
c=C('Figure 1. Round 5B corrected: long-stall rate by configuration (B4, n=20 each)')
c.ax(0,4,0,12,'configuration','mean rate35 (1/s)',[], [0,2,4,6,8,10,12])
for i,(k,col,note) in enumerate([('T0','#1f4e79',None),('T1','#c0504d','2/40 HIGH in B5'),('T3','#4f81bd',None),('T6','#9aa7b4',None)]):
    c.bar(i,float(by[k]['rate35']),col,k,note)
c.g.append('<text x="%d" y="%d" font-family="%s" font-size="9" fill="#555">T1 is not zero: 0.498/s over 40 B5 runs, max 35.4/37.3 ms</text>'%(c.l,c.t+14,SANS))
c.sv('Fig1_round5b_corrected.svg')

# Fig2: C1-a
summ={r['case']:r for r in csv.DictReader(open(os.path.join(R6,'data/processed/c1_by_case.csv')))}
pair={r['case']:r for r in csv.DictReader(open(os.path.join(R6,'data/processed/c1_paired.csv')))}
c=C('Figure 2. C1-a independent validation: rate35 and throughput non-inferiority')
c.ax(0,3,0,12,'configuration','mean rate35 (1/s)',[], [0,2,4,6,8,10,12])
for i,k in enumerate(['T0','T3','T6']):
    c.bar(i,float(summ[k]['rate35']),'#1f4e79' if k=='T0' else '#c0504d',k)
c.g.append('<text x="%d" y="%d" font-family="%s" font-size="9" fill="#222">work ratio (one-sided 95%% lower bound): T3 = %.3f (%.3f) FAIL, T6 = %.3f (%.3f) PASS</text>'%(
    c.l, c.t+16, SANS, float(pair['T3']['work_ratio']), float(pair['T3']['work_lower']), float(pair['T6']['work_ratio']), float(pair['T6']['work_lower'])))
c.sv('Fig2_c1_noninf.svg')
