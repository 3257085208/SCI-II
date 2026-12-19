"""Round 19 controllers. Decision logic consumes only observed features available online.
Rules original/sparse/guard/busy_only are identical to frozen Round 17/18 Policy.
All state is initialized to H5; no stage labels, plan or future information is accepted."""
class Policy:
    def __init__(self, rule, threshold=.95, **kwargs):
        self.rule = rule
        self.threshold = threshold
        self.h100 = False
        self.cooldown = 0
        # Round 19 candidate parameters are explicit/frozen; no adaptive fitting inside Policy.
        self.up_confirm = int(kwargs.get("up_confirm", 3 if rule == "p6" else 5))
        self.up_threshold = float(kwargs.get("up_threshold", 0.80 if rule == "p6" else 0.65))
        self.down_threshold = float(kwargs.get("down_threshold", threshold))
        self.min_rate = float(kwargs.get("min_rate", 1500.0))
        self.rollback_cooldown = int(kwargs.get("rollback_cooldown", 3))
        self.up_cooldown = int(kwargs.get("up_cooldown", 1))
        self.up_streak = 0
        self.last_info = {}
    def step(self, rate, active, cv, busy, boundary, extra=None):
        extra = extra or {}
        want = self.h100
        if self.rule in ("original", "sparse", "guard", "boundary"):
            if active >= .85 or rate >= 4200:
                want = False
            elif rate <= 3800 and (active <= .72 or cv >= 1):
                want = True
            else:
                want = self.h100
            if self.rule != "original" and active <= .72:
                want = True
            if self.rule == "guard" and busy >= self.threshold:
                want = False
            if self.rule == "boundary" and boundary:
                want = False
            before = self.h100
            if before and not want:
                self.h100 = False
                self.cooldown = 3
            elif self.cooldown:
                self.cooldown -= 1
            elif want and not before:
                self.h100 = True
                self.cooldown = 1
            return self.h100, (before != self.h100)
        if self.rule in ("busy_only", "busy50", "busy100", "busy200"):
            # busy50/100/200 are placeholders using the same observed 400 ms busy feature unless
            # the runner supplies sub-window busy in extra["busy_window"]; no hidden future info.
            b = extra.get("busy_window", busy) if self.rule.startswith("busy") and self.rule != "busy_only" else busy
            want = b < self.threshold
            before = self.h100
            if before and not want:
                self.h100 = False
                self.cooldown = 3
            elif self.cooldown:
                self.cooldown -= 1
            elif want and not before:
                self.h100 = True
                self.cooldown = 1
            return self.h100, (before != self.h100)
        if self.rule in ("p6", "p7"):
            before = self.h100
            b = extra.get("busy_window", busy)
            # Fast fallback: at a saturated/unknown boundary, abandon H100 immediately.
            if before and (b >= self.down_threshold or boundary):
                self.h100 = False
                self.cooldown = max(self.cooldown, self.rollback_cooldown)
                self.up_streak = 0
                self.last_info = {"reason": "fast_fallback", "busy": b, "cooldown": self.cooldown}
                return self.h100, True, self.last_info
            # Conservative promotion: require consecutive low-occupancy burst evidence and meaningful rate.
            ev = (b <= self.up_threshold and rate >= self.min_rate and not boundary)
            self.up_streak = self.up_streak + 1 if ev else 0
            if self.cooldown:
                self.cooldown -= 1
                self.last_info = {"reason": "cooldown", "busy": b, "cooldown": self.cooldown, "up_streak": self.up_streak}
                return self.h100, False, self.last_info
            if (not before) and self.up_streak >= self.up_confirm:
                self.h100 = True
                self.up_streak = 0
                self.cooldown = self.up_cooldown
                self.last_info = {"reason": "confirmed_promote", "busy": b, "cooldown": self.cooldown}
                return self.h100, True, self.last_info
            self.last_info = {"reason": "hold", "busy": b, "up_streak": self.up_streak, "h100": self.h100}
            return self.h100, False, self.last_info
        raise ValueError("unknown policy rule " + str(self.rule))
