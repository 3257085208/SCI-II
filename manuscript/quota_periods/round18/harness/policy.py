"""Decision logic consumes observed features only. Units: active and busy in [0,1]."""
class Policy:
    def __init__(self, rule, threshold=.95):
        self.rule=rule
        self.threshold=threshold
        self.h100=False
        self.cooldown=0

    def step(self,rate,active,cv,busy,boundary):
        if active>=.85 or rate>=4200:
            want=False
        elif rate<=3800 and (active<=.72 or cv>=1):
            want=True
        else:
            want=self.h100
        if self.rule!='original' and active<=.72:
            want=True
        if self.rule=='guard' and busy>=self.threshold:
            want=False
        if self.rule=='boundary' and boundary:
            want=False
        if self.rule=='busy_only':
            want=busy<self.threshold
        before=self.h100
        if before and not want:
            self.h100=False
            self.cooldown=3
        elif self.cooldown:
            self.cooldown-=1
        elif want and not before:
            self.h100=True
            self.cooldown=1
        return self.h100, before!=self.h100
