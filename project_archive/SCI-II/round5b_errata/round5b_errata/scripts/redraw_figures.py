#!/usr/bin/env python3
"""redraw_figures.py -- corrected Page001 (two panels) and Page008 (scaled, labelled)."""
import csv, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
R5 = '/Users/marknkx/Desktop/论文/SCI-II/round5b'
sys.path.insert(0, os.path.join(R5, 'models'))
from ideal_budget import Sim
FIG = '/Users/marknkx/Desktop/论文/SCI-II/round5b_errata/figures'
os.makedirs(FIG, exist_ok=True)
SANS = 'Liberation Sans, Arial, Helvetica, sans-serif'

class C:
    def __init__(self, t, w=760, h=470):
        self.w,self.h=w,h; self.l,self.r,self.t,self.b=78,w-24,54,h-66
        self.pw,self.ph=self.r-self.l,self.b-self.t
        self.s=['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'%(w,h,w,h),
                '<rect width="100%" height="100%" fill="#fff"/>',
                '<text x="16" y="26" font-family="%s" font-size="13" font-weight="700" fill="#111">%s</text>'%(SANS,t)]
    def x(self,v): return self.l+(v-self.x0)/(self.x1-self.x0)*self.pw
    def y(self,v): return self.b-(v-self.y0)/(self.y1-self.y0)*self.ph
    def axes(self,x0,x1,y0,y1,xl,yl,xt,yt):
        self.x0,self.x1,self.y0,self.y1=x0,x1,y0,y1
        self.s.append('<rect x="%d" y="%d" width="%d" height="%d" fill="#fff" stroke="#888"/>'%(self.l,self.t,self.pw,self.ph))
        for v in xt:
            self.s.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#eee"/>'%(self.x(v),self.t,self.x(v),self.b))
            self.s.append('<text x="%.1f" y="%d" font-family="%s" font-size="9" text-anchor="middle" fill="#333">%s</text>'%(self.x(v),self.b+14,SANS,v))
        for v in yt:
            self.s.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eee"/>'%(self.l,self.y(v),self.r,self.y(v)))
            self.s.append('<text x="%d" y="%.1f" font-family="%s" font-size="9" text-anchor="end" fill="#333">%s</text>'%(self.l-6,self.y(v)+3,SANS,v))
        self.s.append('<text x="%.1f" y="%d" font-family="%s" font-size="10" text-anchor="middle" fill="#222">%s</text>'%((self.l+self.r)/2,self.h-28,SANS,xl))
        self.s.append('<text transform="translate(20,%.1f) rotate(-90)" font-family="%s" font-size="10" text-anchor="middle" fill="#222">%s</text>'%((self.t+self.b)/2,SANS,yl))
    def dot(self,a,b,col,r=3.2):
        self.s.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>'%(self.x(a),self.y(b),r,col))
    def text(self,x,y,t,size=9,anchor='start',col='#222'):
        self.s.append('<text x="%d" y="%d" font-family="%s" font-size="%s" text-anchor="%s" fill="%s">%s</text>'%(x,y,SANS,size,anchor,col,t))
    def save(self,n):
        self.s.append('</svg>'); open(os.path.join(FIG,n),'w').write('\n'.join(self.s)); print('wrote',n)

# ---- Page001: two panels (timeline of stalls + budget traces)
sim = Sim(qc=25_500_000, phi=25_000_000, warmup=0, measure=200_000_000)
stalls = sim.run()
# budget traces at 1 ms resolution from an independent replay
def replay(qc=25_500_000, phi=25_000_000, T=200):
    qp, pp, pc = 50_000_000, 100_000_000, 50_000_000
    bp, bc = qp, qc
    np_, nc = (phi if phi>0 else pp), pc
    t=0; trace=[]; running=True
    while t < T*1_000_000:
        cand=[np_,nc]
        if bp>0 and bc>0: cand.append(t+min(bp,bc))
        nt=min(cand)
        d=nt-t
        if bp>0 and bc>0: bp-=d; bc-=d
        t=nt
        if t==np_: bp=qp; np_+=pp
        if t==nc: bc=qc; nc+=pc
        trace.append((t/1e6, bp/1e6, bc/1e6))
        if len(trace)>4000: break
    return trace
tr = replay()
ch = C('Figure 1. Ideal two-level budget: timeline (top) and budget traces (bottom)')
# top panel: stall timeline
ch.l, ch.r, ch.t, ch.b = 78, 736, 54, 240
ch.pw, ch.ph = ch.r-ch.l, ch.b-ch.t
ch.x0,ch.x1,ch.y0,ch.y1 = 0,200,0,1
ch.s.append('<rect x="%d" y="%d" width="%d" height="%d" fill="#fff" stroke="#888"/>'%(ch.l,ch.t,ch.pw,ch.ph))
for a,b in stalls:
    if b is None: continue
    col = '#c0504d' if (b-a)/1e6 > 35 else '#9aa7b4'
    x0=ch.x(a/1e6); w=max(1.0,ch.x(b/1e6)-x0)
    ch.s.append('<rect x="%.1f" y="%d" width="%.1f" height="16" fill="%s"/>'%(x0,ch.t+22,w,col))
ch.text(ch.l+6,ch.t+15,'stalls: red = >35 ms, grey = <=35 ms (simulated, 51%, phase 25 ms)',8.5)
for v in (0,50,100,150,200):
    ch.s.append('<text x="%.1f" y="%d" font-family="%s" font-size="9" text-anchor="middle" fill="#333">%s</text>'%(ch.x(v),ch.b+14,SANS,v))
ch.text((ch.l+ch.r)/2,ch.b+28,'time (ms)',9,'middle')
# bottom panel: budget traces
l2,t2,b2=78,270,470
pw2,ph2=658,200
ch.s.append('<rect x="%d" y="%d" width="%d" height="%d" fill="#fff" stroke="#888"/>'%(l2,t2,pw2,ph2))
def X(v): return l2+v/200*pw2
def Y(v): return b2-v/52*ph2
for i in range(len(tr)-1):
    t0,bp0,bc0=tr[i]; t1,bp1,bc1=tr[i+1]
    ch.s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#1f4e79" stroke-width="1.2"/>'%(X(t0),Y(bp0),X(t1),Y(bp1)))
    ch.s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#c0504d" stroke-width="1.2"/>'%(X(t0),Y(bc0),X(t1),Y(bc1)))
ch.text(l2+6,t2+14,'parent budget (blue) and child budget (red), ms remaining',8.5)
for v in (0,25,50):
    ch.s.append('<text x="%d" y="%.1f" font-family="%s" font-size="9" text-anchor="end" fill="#333">%s</text>'%(l2-6,Y(v)+3,SANS,v))
for v in (0,50,100,150,200):
    ch.s.append('<text x="%.1f" y="%d" font-family="%s" font-size="9" text-anchor="middle" fill="#333">%s</text>'%(X(v),b2+14,SANS,v))
ch.text((l2+pw2/2),b2+28,'time (ms)',9,'middle')
ch.save('Page001.svg')

# ---- Page008: throughput vs rate35, scaled x, offset labels
rows=list(csv.DictReader(open(os.path.join(R5,'data/processed/b4_by_case.csv'))))
xs=[float(r['work_per_s'])/1e6 for r in rows]; ys=[float(r['rate35']) for r in rows]
x0,x1=min(xs)*0.97,max(xs)*1.03
ch=C('Figure 8. Long-stall rate vs throughput (B4, mean per configuration)')
ch.axes(x0,x1,0,11,'throughput (10^6 work units/s)','mean rate35 (1/s)',
        [round(x0+ (x1-x0)*k/5) for k in range(6)],[0,2,4,6,8,10])
off={'T0':(-10,-14),'T1':(8,-16),'T2':(8,6),'T3':(-26,10),'T4':(8,10),'T5':(-8,-20),'T6':(8,-8),'T7':(8,6)}
for r in rows:
    x=float(r['work_per_s'])/1e6; y=float(r['rate35'])
    ch.dot(x,y,'#1f4e79',4.0)
    dx,dy=off.get(r['case'],(8,8))
    ch.text(int(ch.x(x))+dx,int(ch.y(y))+dy,r['case'],9)
ch.text(ch.l+8,ch.t+14,'x axis scaled to the data range; labels offset to avoid overlap',8.5)
ch.save('Page008.svg')
