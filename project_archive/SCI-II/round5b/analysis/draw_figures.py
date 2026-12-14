#!/usr/bin/env python3
"""draw_figures.py -- Page001..Page008 for round 5B (SVG, 8-10 pt, white, editable text)."""
import csv, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'models'))
from metrics5b import collect
R5 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(R5,'figures'); OUT = os.path.join(R5,'data/processed')
SANS = 'Liberation Sans, Arial, Helvetica, sans-serif'
os.makedirs(FIG, exist_ok=True)

class Chart:
    def __init__(self, title, w=760, h=470):
        self.w,self.h = w,h
        self.l,self.r,self.t,self.b = 78, w-22, 52, h-64
        self.pw,self.ph = self.r-self.l, self.b-self.t
        self.s = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'%(w,h,w,h),
                  '<rect width="100%" height="100%" fill="#ffffff"/>',
                  '<text x="16" y="26" font-family="%s" font-size="13" font-weight="700" fill="#111">%s</text>'%(SANS,title),
                  '<text x="16" y="42" font-family="%s" font-size="9" fill="#555">round 5B, Linux 6.18.37-x64v3-xanmod1, cgroup v2</text>'%SANS]
    def x(self,v): return self.l+(v-self.x0)/(self.x1-self.x0)*self.pw
    def y(self,v): return self.b-(v-self.y0)/(self.y1-self.y0)*self.ph
    def axes(self,x0,x1,y0,y1,xlab,ylab,xt=None,yt=None):
        self.x0,self.x1,self.y0,self.y1=x0,x1,y0,y1
        s=self.s
        s.append('<rect x="%d" y="%d" width="%d" height="%d" fill="#fff" stroke="#888"/>'%(self.l,self.t,self.pw,self.ph))
        for v in (xt or []):
            s.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#e8e8e8"/>'%(self.x(v),self.t,self.x(v),self.b))
            s.append('<text x="%.1f" y="%d" font-family="%s" font-size="9" text-anchor="middle" fill="#333">%s</text>'%(self.x(v),self.b+14,SANS,v))
        for v in (yt or []):
            s.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#e8e8e8"/>'%(self.l,self.y(v),self.r,self.y(v)))
            s.append('<text x="%d" y="%.1f" font-family="%s" font-size="9" text-anchor="end" fill="#333">%s</text>'%(self.l-6,self.y(v)+3,SANS,v))
        s.append('<text x="%.1f" y="%d" font-family="%s" font-size="10" text-anchor="middle" fill="#222">%s</text>'%((self.l+self.r)/2,self.h-26,SANS,xlab))
        s.append('<text transform="translate(20,%.1f) rotate(-90)" font-family="%s" font-size="10" text-anchor="middle" fill="#222">%s</text>'%((self.t+self.b)/2,SANS,ylab))
    def line(self,pts,color='#1f4e79',width=2,dash=None):
        d=' '.join('%.1f,%.1f'%(self.x(a),self.y(b)) for a,b in pts)
        dd=' stroke-dasharray="%s"'%dash if dash else ''
        self.s.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="%s"%s/>'%(d,color,width,dd))
    def dot(self,a,b,color='#333',r=2.3,op=0.85):
        self.s.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" fill-opacity="%s"/>'%(self.x(a),self.y(b),r,color,op))
    def bar(self,x0,x1,y0,y1,color):
        self.s.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" fill-opacity="0.85"/>'%(
            self.x(x0),self.y(y1),max(1,self.x(x1)-self.x(x0)),max(1,self.y(y0)-self.y(y1)),color))
    def text(self,x,y,t,size=9,anchor='start',color='#222',weight='400'):
        self.s.append('<text x="%d" y="%d" font-family="%s" font-size="%s" text-anchor="%s" fill="%s" font-weight="%s">%s</text>'%(x,y,SANS,size,anchor,color,weight,t))
    def save(self,name):
        self.s.append('</svg>')
        open(os.path.join(FIG,name),'w').write('\n'.join(self.s))
        print('wrote', name)

# Page001: budget timeline (simulated M0, clearly labelled)
from ideal_budget import Sim
ch = Chart('Figure 1. Two-level budget timeline (simulated ideal model, 51%, phase 25 ms)')
ch.axes(0,200,0,100,'time (ms)','budget (ms)',[0,50,100,150,200],[0,25,50,75,100])
for qc,off,col,lab in ((25_000_000,72,'#9aa7b4','child 50%'),(25_500_000,44,'#1f4e79','child 51%')):
    s = Sim(qc=qc, phi=25_000_000, warmup=0, measure=200_000_000)
    for a,b in s.run():
        if b is None: continue
        ch.s.append('<rect x="%.1f" y="%d" width="%.1f" height="12" fill="%s" fill-opacity="0.55"/>'%(ch.x(a/1e6),off,max(1,ch.x(b/1e6)-ch.x(a/1e6)),col))
ch.text(ch.l+8,38,'child 51%: alternating 50 ms stalls',9,'start','#1f4e79')
ch.text(ch.l+8,66,'child 50%: 25 ms only',9,'start','#5a6672')
ch.text(ch.l+8,ch.b-8,'bars = stalled intervals; simulated data',8.5,'start','#666')
ch.save('Page001.svg')

# Page002: ideal model vs observed boundary (B1 bins)
bins = list(csv.DictReader(open(os.path.join(OUT,'b1_bins.csv'))))
ch = Chart('Figure 2. Ideal model boundary vs measured rate35 (B1)')
ch.axes(8,32,0,11,'warm-up phase delta (ms)','mean rate35 (1/s)',[8,12,16,20,24,26,28,30,32],[0,2,4,6,8,10])
for b in bins:
    if b['n'] in ('','0'): continue
    lo,hi = float(b['lo']),float(b['hi']); v=float(b['rate35_mean'])
    ch.bar(lo,hi,0,v,'#c0504d' if float(b['high_frac'] or 0)>=0.5 else '#4f81bd')
ch.line([(9.5,10),(9.5,0)],'#1f4e79',1.2,'4,3')
ch.line([(25.5,11),(25.5,0)],'#1f4e79',1.2,'4,3')
ch.text(ch.x(9.7),ch.t+14,'M0 lower bound 9.5',8.5,'start','#1f4e79')
ch.text(ch.x(25.7),ch.t+14,'M0 upper bound 25.5',8.5,'start','#1f4e79')
ch.save('Page002.svg')

# Page003: fine long-stall distribution 25-30 ms
runs = list(csv.DictReader(open(os.path.join(OUT,'b1_runs.csv'))))
ch = Chart('Figure 3. Long stalls in the 24-30 ms phase region (B1, per run)')
ch.axes(24,30,0,60,'warm-up phase delta (ms)','max stall (ms)',[24,25,26,27,28,29,30],[0,10,20,30,40,50,60])
for r in runs:
    ph=float(r['phase'])
    if 24<=ph<=30:
        ch.dot(ph,float(r['max_ms']),'#c0504d' if float(r['rate35'])>=6 else '#4f81bd',3.0,0.9)
ch.line([(24,35),(30,35)],'#666',1,'4,3')
ch.text(ch.x(24.1),ch.y(35)-5,'HIGH threshold (35 ms)',8.5,'start','#555')
ch.save('Page003.svg')

# Page004: phase error and drift
drift = list(csv.DictReader(open(os.path.join(OUT,'b2_phase_drift.csv'))))
ch = Chart('Figure 4. Warm-up vs measurement phase (B2)')
ch.axes(0,50,0,50,'warm-up phase (ms)','measurement phase (ms)',[0,10,20,30,40,50],[0,10,20,30,40,50])
ch.line([(0,0),(50,50)],'#999',1,'4,3')
for r in drift:
    if r['phase_meas']:
        ch.dot(float(r['phase_warm']),float(r['phase_meas']),'#1f4e79',2.6,0.85)
ch.text(ch.x(2),ch.y(47),'points: runs; dashed: identity',8.5,'start','#555')
ch.save('Page004.svg')

# Page005/006: by-config rate35 and throughput
by = list(csv.DictReader(open(os.path.join(OUT,'b4_by_case.csv'))))
labels=[r['case'] for r in by]
ch = Chart('Figure 5. rate35 by child period configuration (B4)')
ch.axes(0,len(by),0,11,'configuration','mean rate35 (1/s)',[], [0,2,4,6,8,10])
for i,r in enumerate(by):
    ch.bar(i+0.15,i+0.85,0,float(r['rate35']),'#1f4e79')
    ch.text(int(ch.x(i+0.5)), ch.b+14, r['case'], 9, 'middle', '#333')
ch.save('Page005.svg')

ch = Chart('Figure 6. Throughput by configuration (B4)')
mx = max(float(r['work_per_s']) for r in by)*1.1
ch.axes(0,len(by),0,mx,'configuration','work units per second',[], [0,int(mx/2),int(mx)])
for i,r in enumerate(by):
    ch.bar(i+0.15,i+0.85,0,float(r['work_per_s']),'#4f81bd')
    ch.text(int(ch.x(i+0.5)), ch.b+14, r['case'], 9, 'middle', '#333')
ch.save('Page006.svg')

# Page007: B5 validation
try:
    b5 = json.load(open(os.path.join(OUT,'b5_summary.json')))
    ch = Chart('Figure 7. Independent validation: rate35 differences vs T0 (B5)')
    ch.axes(0,3,-12,4,'comparison','rate35 difference (1/s)',[], [-12,-8,-4,0,4])
    xs = [('CAND','#c0504d',1),('T1','#4f81bd',2)]
    for name,col,i in xs:
        if name in b5:
            m=b5[name]['d_rate35']; lo=b5[name]['d_rate35_lo']; hi=b5[name]['d_rate35_hi']
            ch.s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>'%(ch.x(i),ch.y(lo),ch.x(i),ch.y(hi),col))
            ch.dot(i,m,col,4.0,1.0)
            ch.text(int(ch.x(i)), ch.b+14, name, 9, 'middle', '#333')
    ch.line([(0,0),(3,0)],'#666',1,'4,3')
    ch.text(ch.l+8, ch.t+14, 'negative = fewer long stalls than T0', 8.5, 'start', '#555')
    ch.save('Page007.svg')
except Exception as e:
    print('page007 skipped', e)

# Page008: tradeoff
ch = Chart('Figure 8. Long-stall rate vs throughput (B4, mean per configuration)')
mx = max(float(r['work_per_s']) for r in by)*1.05
ch.axes(0,mx,0,11,'throughput (work units/s)','mean rate35 (1/s)',[0,int(mx/2),int(mx)],[0,2,4,6,8,10])
for r in by:
    ch.dot(float(r['work_per_s']),float(r['rate35']),'#1f4e79',4.0,0.9)
    ch.text(int(ch.x(float(r['work_per_s'])))+7, int(ch.y(float(r['rate35'])))-5, r['case'], 9, 'start','#333')
ch.save('Page008.svg')
print('done')