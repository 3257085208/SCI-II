<!-- Journal of Grid Computing — front matter (Springer, hybrid) -->

# Observation-Calibrated Safe Capacity for Oversubscribed Cloud Hosts

**Kaixiang Nie**

Fujian Chuanzheng Communications College, Fuzhou, Fujian, China

*Corresponding author:* Kaixiang Nie, me@niekaixiang.com

## Abstract

Small providers sell cheap virtual private servers (VPS) by packing many mostly idle tenants onto a few physical cores, so oversubscription is the arithmetic of the business rather than an option. Capacity decisions rest on three numbers: reported usage, average host utilization, and a static oversubscription ratio; each fails here for a structural reason. A binding quota truncates demand, so reported usage is only a lower bound; we characterize when a throttle-corrected estimate recovers demand, and show that no estimator seeing only aggregate usage and throttle counters can be correct for all workloads. Tenant bursts share phase structure, so two fleets with the same average duty differ several-fold in capacity, 28 against 8 seats at 20% duty and a customer bar of P5 at or above 70%, and the same axis is a control knob: with identical tenants and an unchanged pool, splitting a fleet into k anti-phase groups multiplies safe capacity by k, 2x and 4x in a controlled intervention. Sampling resolution then decides whether the bursts are visible at all. We combine the three into a capacity procedure, a corrected demand estimate, a phase-aware admission rule and a sampling requirement, implemented as a controller and evaluated on a nested host, a 96-thread machine carrying a 64-VM fleet, and read-only telemetry from two production hosts. The controller holds the customer bar at 16-20 tenants under randomized phases and stops at 8 under aligned phases, where a utilization-based baseline oversells to 40 and drops customer P5 to 16%.

**Keywords:** Cloud resource management; Oversubscription; Admission control; Phase arrangement; Censored demand; Tail latency

**Mathematics Subject Classification (MSC 2020):** 68M14; 68M20; 90B18; 62G15

---

