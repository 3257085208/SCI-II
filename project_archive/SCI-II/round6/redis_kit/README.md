# Redis kit (C3) -- ready to run, BLOCKED on this host

Status: **BLOCKED_NO_REDIS**. The authorised VPS has no redis-server/redis-cli and no
outbound network (`/dev/tcp/deb.debian.org/80` fails), so the package cannot be installed.
No container/emulation substitutes are permitted.

## Protocol (preregistered)

1. Pilot calibration (excluded): Redis on CPU 0 inside parent/child, client on CPU 1;
   measure max stable throughput with the child limit removed; pick rates at 65-75% and 85%
   of the 50% capacity; verify nr_throttled increases and client CPU < 50%.
2. Formal A/B: T0/T1/T3/T6, >=20 blocks per rate, fresh cgroups, Redis warm >=5 s,
   measure >=30 s; metrics p50..p99.9, frac>35ms, frac>50ms, CPU, nr_throttled, phase.

## Files

- `bench_client.py` -- open-loop fixed-rate client, per-request send/done timestamps.
- `statmon.py` -- 1 ms cpu.stat sampler.
- `run_trial.sh` -- one trial end-to-end.
- `analyze_redis.py` -- ECDF and tail metrics per trial.

## Run

    bash run_trial.sh T0 "50000 100000" "25500 50000" 2000 30 ./out/T0_b00 get
    python3 analyze_redis.py ./out