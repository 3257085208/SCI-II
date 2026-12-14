#!/usr/bin/env python3
"""fig_cross_kernel.py -- Fig1: rate35 by kernel/config across nodes."""
import json, os
U='/Users/marknkx/Desktop/论文/SCI-II/round6_unblocked'
SANS='Liberation Sans, Arial, Helvetica, sans-serif'
data=[('6.18 xanmod\nLEC-005',{'T0':4.42,'T1':0.0,'T3':0.0,'T6':0.0}),
      ('6.12 AMD\nLEC-069',{'T0':4.25,'T1':0.45,'T3':0.0,'T6':0.0}),
      ('6.12 Intel\nLEC-058',{'T0':4.26,'T1':0.52,'T3':0.015,'T6':0.02}),
      ('6.1 x86\nLEC-039',{'T0':0.007,'T1':0.013,'T3':0.0,'T6':0.113}),
      ('6.1 ARM64\nLEC-018',{'T0':0.0,'T1':0.0,'T3':0.0,'T6':0.0})]
w,h=760,440; l,r,t,b=80,w-24,58,h-86; pw,ph=r-l,b-t
s=['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'%(w,h,w,h),
   '<rect width="100%" height="100%" fill="#fff"/>',
   '<text x="16" y="26" font-family="%s" font-size="13" font-weight="700" fill="#111">Figure 1. Long-stall rate by kernel and configuration</text>'%SANS,
   '<text x="16" y="42" font-family="%s" font-size="9" fill="#555">T0=51pct/50ms, T1=50pct/50ms, T3=51pct/25ms, T6=51pct/5ms; mean per node</text>'%SANS,
   '<rect x="%d" y="%d" width="%d" height="%d" fill="#fff" stroke="#888"/>'%(l,t,pw,ph)]
ymax=5.0
for v in (0,1,2,3,4,5):
    y=b-v/ymax*ph
    s.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eee"/>'%(l,y,r,y))
    s.append('<text x="%d" y="%.1f" font-family="%s" font-size="9" text-anchor="end" fill="#333">%s</text>'%(l-6,y+3,SANS,v))
cols={'T0':'#1f4e79','T1':'#c0504d','T3':'#4f81bd','T6':'#9aa7b4'}
n=len(data); gw=pw/n
for i,(name,vals) in enumerate(data):
    x0=l+i*gw
    bw=gw*0.16
    for j,k in enumerate(('T0','T1','T3','T6')):
        v=vals[k]; y0=b; y1=b-v/ymax*ph
        xx=x0+gw*0.12+j*bw*1.15
        s.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>'%(xx,y1,bw,max(1,y0-y1),cols[k]))
    s.append('<text x="%.1f" y="%d" font-family="%s" font-size="9" text-anchor="middle" fill="#333">%s</text>'.replace('%s','%s')%(x0+gw/2,b+16,SANS,name.split(chr(10))[0]))
    s.append('<text x="%.1f" y="%d" font-family="%s" font-size="8" text-anchor="middle" fill="#666">%s</text>'%(x0+gw/2,b+28,SANS,name.split(chr(10))[1]))
xs=[l+10, l+90, l+170, l+250]
for j,(k,xx) in enumerate(zip(('T0','T1','T3','T6'),xs)):
    s.append('<rect x="%d" y="%d" width="10" height="10" fill="%s"/>'%(xx,t-8,cols[k]))
    s.append('<text x="%d" y="%d" font-family="%s" font-size="9" fill="#333">%s</text>'%(xx+14,t+1,SANS,k))
s.append('<text x="%.1f" y="%d" font-family="%s" font-size="10" text-anchor="middle" fill="#222">kernel / node</text>'%((l+r)/2,h-40,SANS))
s.append('<text transform="translate(22,%.1f) rotate(-90)" font-family="%s" font-size="10" text-anchor="middle" fill="#222">mean rate35 (1/s)</text>'%((t+b)/2,SANS))
s.append('</svg>')
open(os.path.join(U,'figures','Fig1_cross_kernel.svg'),'w').write('\n'.join(s))
print('wrote Fig1')