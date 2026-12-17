# 08 — Experiment E: multicore / multi-worker external validity — BLOCKED_NO_MULTICORE_NODE

Status: BLOCKED_NO_MULTICORE_NODE.

- The only authorized, reachable and idle experimental guests available for Round 15 are LEC-069 (2 visible vCPUs) and LEC-058 (2 visible vCPUs). Pre-existing topology: LEC-069 reports 2 cores x 1 thread; LEC-058 reports 1 core x 2 threads in the guest (lscpu); physical host topology is UNKNOWN.
- Experiment E requires a guest with at least 3 available vCPUs so that a driver/observer core can be reserved while two service workers are placed either on one shared or on two separate cores at equal aggregate quota. With two vCPUs the driver shares a core with a worker; LIVE_VALIDATION.md explicitly says a two-vCPU guest with no spare driver core must not be labelled a matched multicore test.
- Other inventory nodes are unreachable or not authorized for this round; LEC-065 was never contacted; no server was rented or purchased.
- No E0/E1/E2 data exists. Questions 15 (period inversion under multicore, multi-worker effects, partial runtime silo error) remain open. All Round 15 conclusions are restricted to two pinned 2-vCPU guests with one Redis server process pinned to CPU0 and the driver on CPU1; nothing in this archive supports or refutes multicore validity.
