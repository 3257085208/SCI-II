import time, sys
N = int(sys.argv[1]) if len(sys.argv) > 1 else 4000000
MOD = 1000003
s = 0
t0 = time.perf_counter()
for i in range(N):
    s = (s + (i * i) % MOD) % MOD
elapsed = time.perf_counter() - t0
print("FIXED_COMPUTE N=%d sum=%d elapsed=%.6f" % (N, s, elapsed))
