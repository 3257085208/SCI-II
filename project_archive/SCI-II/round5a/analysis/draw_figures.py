#!/usr/bin/env python3
"""draw_figures.py -- Page001..Page005, native SVG, 8-10 pt, white background."""
import csv, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'models'))
from ideal_budget import Sim, summarize

R5 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(R5, 'figures')
os.makedirs(FIG, exist_ok=True)
SANS = 'Liberation Sans, Arial, Helvetica, sans-serif'

class Chart:
    def __init__(self, title, w=720, h=460):
        self.w, self.h = w, h
        self.l, self.r, self.t, self.b = 70, w-20, 48, h-58
        self.pw, self.ph = self.r-self.l, self.b-self.t
        self.s = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (w,h,w,h),
                  '<rect width="100%%" height="100%%" fill="#ffffff"/>',
                  '<text x="16" y="26" font-family="%s" font-size="13" font-weight="700" fill="#111">%s</text>' % (SANS, title)]
    def x(self, v): return self.l + (v-self.x0)/(self.x1-self.x0)*self.pw
    def y(self, v): return self.b - (v-self.y0)/(self.y1-self.y0)*self.ph
    def axes(self, x0,x1,y0,y1, xlab, ylab, xticks=None, yticks=None):
        self.x0,self.x1,self.y0,self.y1 = x0,x1,y0,y1
        s = self.s
        s.append('<rect x="%d" y="%d" width="%d" height="%d" fill="#fff" stroke="#888" stroke-width="1"/>' % (self.l,self.t,self.pw,self.ph))
        for v in (xticks or []):
            s.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#e6e6e6"/>' % (self.x(v),self.t,self.x(v),self.b))
            s.append('<text x="%.1f" y="%d" font-family="%s" font-size="9" text-anchor="middle" fill="#333">%s</text>' % (self.x(v), self.b+14, SANS, v))
        for v in (yticks or []):
            s.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#e6e6e6"/>' % (self.l,self.y(v),self.r,self.y(v)))
            s.append('<text x="%d" y="%.1f" font-family="%s" font-size="9" text-anchor="end" fill="#333">%s</text>' % (self.l-6, self.y(v)+3, SANS, v))
        s.append('<text x="%.1f" y="%d" font-family="%s" font-size="10" text-anchor="middle" fill="#222">%s</text>' % ((self.l+self.r)/2, self.h-24, SANS, xlab))
        s.append('<text transform="translate(18,%.1f) rotate(-90)" font-family="%s" font-size="10" text-anchor="middle" fill="#222">%s</text>' % ((self.t+self.b)/2, SANS, ylab))
    def line(self, pts, color='#1f4e79', width=2, dash=None):
        d = ' '.join('%.1f,%.1f' % (self.x(a), self.y(b)) for a,b in pts)
        dd = ' stroke-dasharray="%s"' % dash if dash else ''
        self.s.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="%s"%s/>' % (d,color,width,dd))
    def dot(self, a, b, color='#444', r=2.2, op=0.8):
        self.s.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" fill-opacity="%s"/>' % (self.x(a),self.y(b),r,color,op))
    def text(self, x, y, t, size=10, anchor='start', color='#222', weight='400'):
        self.s.append('<text x="%d" y="%d" font-family="%s" font-size="%s" text-anchor="%s" fill="%s" font-weight="%s">%s</text>' % (x,y,SANS,size,anchor,color,weight,t))
    def save(self, name):
        self.s.append('</svg>')
        open(os.path.join(FIG,name),'w').write('\n'.join(self.s))
        print('wrote', name)

def m0_curve(qc, step=0.25):
    pts = []; x = 0.0
    while x <= 50.0001:
        s = Sim(qc=int(round(qc*1e6)), phi=int(round(x*1e6)))
        r = summarize(s.run(), s.warmup, s.measure)
        pts.append((x, r['max_ms']))
        x += step
    return pts

# Page001: timeline of budgets (schematic, from the simulator state trace)
def page001():
    ch = Chart('Figure 1. Ideal two-level budget timeline (Qc=51%, phase=25 ms)')
    ch.axes(0, 300, 0, 100, 'time (ms)', 'budget (ms)', [0,50,100,150,200,250,300], [0,25,50,75,100])
    # draw run/stall intervals from the simulator
    for qc, col, off in ((25_000_000,'#9aa7b4',0),(25_500_000,'#1f4e79',0)):
        s = Sim(qc=qc, phi=25_000_000, warmup=0, measure=300_000_000)
        st = s.run()
        yb = 74 if qc==25_000_000 else 46
        for a,b in st:
            if b is None: continue
            ch.s.append('<rect x="%.1f" y="%d" width="%.1f" height="12" fill="%s" fill-opacity="0.55"/>' % (ch.x(a/1e6), yb, max(1.0,ch.x(b/1e6)-ch.x(a/1e6)), col))
    ch.text(ch.l+8, 40, 'child 51% (25.5 ms): long 50 ms stalls', 9, 'start', '#1f4e79')
    ch.text(ch.l+8, 68, 'child 50% (25.0 ms): only 25 ms stalls', 9, 'start', '#6b7785')
    ch.save('Page001.svg')

page001()

# Page002: phase vs theoretical max stall
ch = Chart('Figure 2. Ideal model: max stall vs relative phase')
ch.axes(0, 50, 0, 55, 'relative phase delta (ms, mod 50)', 'max stall (ms)', [0,10,20,30,40,50], [0,10,20,30,40,50])
for qc, col in ((25.0,'#9aa7b4'),(25.25,'#4f81bd'),(25.5,'#1f4e79'),(26.0,'#c0504d')):
    ch.line(m0_curve(qc), col, 2)
    ch.text(ch.x(46), ch.y(m0_curve(qc)[-1][1])-4, '%d%%' % round(qc/25*50), 9, 'end', col)
ch.line([(0,35),(50,35)], '#666', 1, '4,3')
ch.text(ch.l+6, ch.y(35)-4, 'HIGH threshold (35 ms)', 8.5, 'start', '#555')
ch.save('Page002.svg')

# Page003: observed phase vs max stall (round 4) + M0 curve
rows = [r for r in csv.DictReader(open(os.path.join(R5,'data/historical/round4_reanalysis.csv'))) if r['delta_phase']!='']
ch = Chart('Figure 3. Round-4 observations vs ideal model (all 240 double-level runs)')
ch.axes(0, 50, 0, 58, 'estimate phase delta (ms)', 'observed max stall (ms)', [0,10,20,30,40,50], [0,10,20,30,40,50])
for qc, col in ((25.0,'#9aa7b4'),(25.25,'#4f81bd'),(25.5,'#1f4e79'),(26.0,'#c0504d'),(27.5,'#e36c09')):
    ch.line(m0_curve(qc), col, 1.4, '5,3')
cols = {'A_50':'#9aa7b4','C_50p5':'#4f81bd','B_51':'#1f4e79','D_52':'#c0504d','E_55':'#e36c09'}
for r in rows:
    ch.dot(float(r['delta_phase']), float(r['max_ms']), cols.get(r['case'],'#666'), 2.0, 0.75)
ch.text(ch.x(2), ch.y(56), 'points: observations; dashed: M0 prediction', 8.5, 'start', '#555')
ch.save('Page003.svg')

# Page004: heatmap of ideal max stall over (quota, phase)
ch = Chart('Figure 4. Ideal model risk map: max stall (ms) over quota and phase')
qcs = [25.0 + 0.05*i for i in range(21)]   # 50.0 .. 52.0%
ch.axes(0, 50, 50.0, 52.0, 'relative phase delta (ms)', 'child quota (%)', [0,10,20,30,40,50], [50.0, 50.5, 51.0, 51.5, 52.0])
for qi, qc in enumerate(qcs):
    for x in range(0, 50, 1):
        s = Sim(qc=int(round(qc*1e6)), phi=int(x*1e6))
        mx = summarize(s.run(), s.warmup, s.measure)['max_ms']
        c = '#1f4e79' if mx > 45 else ('#4f81bd' if mx > 35 else ('#c9d6e5' if mx > 26 else '#f2f2f2'))
        ch.s.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (ch.x(x), ch.y(qc+0.05), ch.pw/50+0.4, ch.ph/len(qcs)+0.3, c))
ch.text(ch.r-6, ch.t+14, '>45 ms', 8.5, 'end', '#1f4e79')
ch.text(ch.r-6, ch.t+28, '35-45 ms', 8.5, 'end', '#4f81bd')
ch.text(ch.r-6, ch.t+42, '<=35 ms', 8.5, 'end', '#8a97a6')
ch.save('Page004.svg')

# Page005: model residual vs phase
ch = Chart('Figure 5. Residual of the ideal model vs phase (round 4)')
ch.axes(0, 50, -12, 12, 'estimate phase delta (ms)', 'observed rate35 - M0 rate35 (1/s)', [0,10,20,30,40,50], [-10,-5,0,5,10])
ch.line([(0,0),(50,0)], '#666', 1, '4,3')
cache = {}
def m0rate(qc, phi):
    if qc not in cache:
        cache[qc] = {round(0.5*i,1): None for i in range(101)}
    key = round(phi*2)/2
    if cache[qc].get(key) is None:
        s = Sim(qc=int(round(qc*1e6)), phi=int(round(key*1e6)))
        cache[qc][key] = summarize(s.run(), s.warmup, s.measure)['rate35']
    return cache[qc][key]
QC = {'A_50':25.0,'B_51':25.5,'C_50p5':25.25,'D_52':26.0,'E_55':27.5}
for r in rows:
    ph = float(r['delta_phase']); qc = QC[r['case']]
    ch.dot(ph, float(r['rate35']) - m0rate(qc, ph), cols.get(r['case'],'#666'), 2.0, 0.75)
ch.save('Page005.svg')
print('figures done')