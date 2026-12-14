"""Candidate for future evaluation only. Never writes host configuration."""
class Selector:
    def __init__(self,screen):
        if screen['advance'] is not True:raise ValueError('screen did not pass')
        self.base=screen['fixed']
        self.actions=dict(screen['by_mode'])
        if not all(x in {'H5','H10','H25','H50','H100'} for x in [self.base,*self.actions.values()]):raise ValueError('invalid setting')
        self.current=self.base
        self.previous=None
        self.cooldown=0
    def step(self,label,unsafe=False):
        # Called once per completed 5 s interval. Unknown labels fall back to fixed.
        if unsafe or label not in self.actions:
            self.previous=None
            self.current=self.base
            self.cooldown=6
        else:
            if self.cooldown:self.cooldown-=1
            elif self.previous==label and self.current!=self.actions[label]:
                self.current=self.actions[label]
                self.cooldown=3
            self.previous=label
        return self.current
