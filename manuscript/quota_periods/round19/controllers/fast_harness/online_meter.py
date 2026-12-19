"""Passive per-client monitor. One serialized monotonic event stream, timestamps in us."""
class Meter:
    def __init__(self,start=0):
        self.last=start
        self.end=start+400000
        self.pending=0
        self.covered=0

    def advance(self,t):
        if t<self.last:raise ValueError('time reversal')
        windows=[]
        while t>=self.end:
            if self.pending:self.covered+=self.end-self.last
            windows.append((self.end,self.covered/400000,self.pending))
            self.last=self.end
            self.end+=400000
            self.covered=0
        if self.pending:self.covered+=t-self.last
        self.last=t
        return windows

    def event(self,t,delta):
        if delta not in (-1,1) or self.pending+delta<0:raise ValueError('invalid event')
        windows=self.advance(t)
        self.pending+=delta
        return windows
