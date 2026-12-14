/* cpu_load.c -- single-threaded CPU accounting workload for hierarchical
 * cgroup v2 CPU-quota experiments.
 *
 * Per sample it records CLOCK_MONOTONIC_RAW (wall) and CLOCK_THREAD_CPUTIME_ID
 * (thread CPU time). Samples are buffered in memory and written once at the
 * end of the run, so there is no disk I/O during the measurement window.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define NS 1000000000ull
#define VERSION "1.4"

typedef struct { uint64_t t_raw; uint64_t t_cpu; } sample_t;

static volatile sig_atomic_t g_stop = 0;
static void on_sig(int s) { (void)s; g_stop = 1; }

static inline uint64_t clk_raw(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC_RAW, &ts);
    return (uint64_t)ts.tv_sec * NS + (uint64_t)ts.tv_nsec;
}
static inline uint64_t clk_cpu(void) {
    struct timespec ts;
    clock_gettime(CLOCK_THREAD_CPUTIME_ID, &ts);
    return (uint64_t)ts.tv_sec * NS + (uint64_t)ts.tv_nsec;
}
static inline uint64_t clk_mono(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * NS + (uint64_t)ts.tv_nsec;
}

/* Verifiable integer workload: xorshift64 mixing chain. noinline so the
 * compiler cannot fold it away; the final state is written to the meta file. */
__attribute__((noinline))
static uint64_t burn(uint64_t s, int iters) {
    for (int i = 0; i < iters; i++) {
        s ^= s << 13;
        s ^= s >> 7;
        s ^= s << 17;
        s += 0x9E3779B97F4A7C15ull;
    }
    return s;
}

static void sleep_ns(uint64_t ns) {
    struct timespec ts;
    ts.tv_sec = (time_t)(ns / NS);
    ts.tv_nsec = (long)(ns % NS);
    while (nanosleep(&ts, &ts) == -1 && errno == EINTR && !g_stop) { }
}

static void sleep_until_mono(uint64_t abs_ns) {
    struct timespec ts;
    ts.tv_sec = (time_t)(abs_ns / NS);
    ts.tv_nsec = (long)(abs_ns % NS);
    while (clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &ts, NULL) == EINTR && !g_stop) { }
}

static int self_attach(const char *cg) {
    char path[512];
    snprintf(path, sizeof(path), "%s/cgroup.procs", cg);
    int fd = open(path, O_WRONLY | O_CLOEXEC);
    if (fd < 0) { fprintf(stderr, "open %s: %s\n", path, strerror(errno)); return -1; }
    char buf[32];
    int n = snprintf(buf, sizeof(buf), "%d\n", (int)getpid());
    ssize_t w = write(fd, buf, (size_t)n);
    close(fd);
    if (w != n) { fprintf(stderr, "write %s failed\n", path); return -1; }
    return 0;
}

static uint64_t g_state = 0x243F6A8885A308D3ull;

static uint64_t run_phase(uint64_t dur_ns, int iters, int record,
                          sample_t *buf, size_t cap, size_t *n_out) {
    uint64_t t0 = clk_raw();
    uint64_t t_end = t0 + dur_ns;
    uint64_t work = 0;
    size_t n = 0;
    uint64_t s = g_state;
    while (!g_stop) {
        s = burn(s, iters);
        work += (uint64_t)iters;
        uint64_t tr = clk_raw();
        uint64_t tc = clk_cpu();
        if (record && n < cap) { buf[n].t_raw = tr; buf[n].t_cpu = tc; n++; }
        if (tr >= t_end) break;
    }
    g_state = s;
    *n_out = n;
    return work;
}

static void measure_timer_overhead(uint64_t *mn, uint64_t *av, uint64_t *mx, int n) {
    uint64_t min = (uint64_t)-1, max = 0, sum = 0;
    for (int i = 0; i < n; i++) {
        uint64_t a = clk_raw();
        uint64_t b = clk_cpu();
        uint64_t c = clk_raw();
        uint64_t d = c - a; (void)b;
        if (d < min) min = d;
        if (d > max) max = d;
        sum += d;
    }
    *mn = min; *mx = max; *av = sum / (uint64_t)n;
}

static double calibrate(int *iters_out, uint64_t target_ns) {
    uint64_t best = (uint64_t)-1;
    for (int r = 0; r < 25; r++) {
        uint64_t a = clk_raw();
        g_state = burn(g_state, 2000);
        uint64_t b = clk_raw();
        if (b - a < best) best = b - a;
    }
    double ns_per_iter = (double)best / 2000.0;
    int iters = (int)((double)target_ns / ns_per_iter);
    if (iters < 50) iters = 50;
    *iters_out = iters;
    return ns_per_iter;
}

static void usage(void) {
    fprintf(stderr, "usage: cpu_load --cpu N --warmup-ms W --idle-ms I --measure-ms M --mode MODE --out-prefix P [--warm-prefix Q] [--beacon F] [--cgroup DIR] [--target-sample-us U] [--burst-on-ms A --burst-off-ms B] [--label S] [--id S]\n");
    fprintf(stderr, "  MODE: direct | idle | bursty\n");
}

int main(int argc, char **argv) {
    int cpu = 0, warmup_ms = 0, idle_ms = 0, measure_ms = 5000;
    const char *mode = "direct", *prefix = NULL, *warm_prefix = NULL, *beacon = NULL, *cg = NULL, *label = "", *rid = "";
    int burst_on = 10, burst_off = 10, cycles = 1;
    uint64_t target_sample_ns = 250000;
    int iters_per_sample = 0;
    for (int i = 1; i < argc; i++) {
        const char *a = argv[i];
        if (!strcmp(a, "--cpu")) cpu = atoi(argv[++i]);
        else if (!strcmp(a, "--warmup-ms")) warmup_ms = atoi(argv[++i]);
        else if (!strcmp(a, "--idle-ms")) idle_ms = atoi(argv[++i]);
        else if (!strcmp(a, "--measure-ms")) measure_ms = atoi(argv[++i]);
        else if (!strcmp(a, "--mode")) mode = argv[++i];
        else if (!strcmp(a, "--out-prefix")) prefix = argv[++i];
        else if (!strcmp(a, "--warm-prefix")) warm_prefix = argv[++i];
        else if (!strcmp(a, "--beacon")) beacon = argv[++i];
        else if (!strcmp(a, "--cgroup")) cg = argv[++i];
        else if (!strcmp(a, "--label")) label = argv[++i];
        else if (!strcmp(a, "--id")) rid = argv[++i];
        else if (!strcmp(a, "--target-sample-us")) target_sample_ns = (uint64_t)atoll(argv[++i]) * 1000ull;
        else if (!strcmp(a, "--burst-on-ms")) burst_on = atoi(argv[++i]);
        else if (!strcmp(a, "--burst-off-ms")) burst_off = atoi(argv[++i]);
        else if (!strcmp(a, "--iters-per-sample")) iters_per_sample = atoi(argv[++i]);
        else if (!strcmp(a, "--cycles")) cycles = atoi(argv[++i]);
        else { usage(); return 2; }
    }
    if (!prefix) { usage(); return 2; }

    signal(SIGINT, on_sig); signal(SIGTERM, on_sig);

    if (cg) { if (self_attach(cg) != 0) return 3; }
    cpu_set_t set; CPU_ZERO(&set); CPU_SET(cpu, &set);
    if (sched_setaffinity(0, sizeof(set), &set) != 0) {
        fprintf(stderr, "sched_setaffinity(%d): %s\n", cpu, strerror(errno)); return 4;
    }
    int got_cpu = sched_getcpu();
    uint64_t mono_start = clk_mono();

    int iters = 0;
    double ns_per_iter = calibrate(&iters, target_sample_ns);
    int calib_iters = iters;
    /* Sampling cadence is deliberately work-driven and NOT derived from the
     * calibration: the observed per-iteration cost of this guest varies with
     * host scheduling (measured 2.2-6.2 ns/iter on the same vCPU), so a
     * calibration-derived cadence would silently change the sampling interval.
     * A fixed chunk keeps the cadence comparable across runs. */
    iters = iters_per_sample > 0 ? iters_per_sample : 65536;
    uint64_t ov_min, ov_avg, ov_max;
    measure_timer_overhead(&ov_min, &ov_avg, &ov_max, 20000);

    /* worst case: 20 us per sample; buffer is sized for that and the run is
     * marked truncated if it ever fills up */
    if (cycles < 1) cycles = 1;
    size_t cap = (size_t)((double)(warmup_ms + measure_ms * cycles) * 1e6 / 20000.0) + 8192;
    sample_t *buf = (sample_t *)malloc(cap * sizeof(sample_t));
    if (!buf) { fprintf(stderr, "malloc failed (%zu samples)\n", cap); return 5; }

    uint64_t t_real0 = (uint64_t)time(NULL);
    uint64_t raw_start = clk_raw();
    uint64_t cpu_start = clk_cpu();
    size_t n = 0, n_warm = 0, n_dummy = 0;
    uint64_t work = 0;

    if (warmup_ms > 0) {
        if (!strcmp(mode, "bursty")) {
            uint64_t t_end = clk_raw() + (uint64_t)warmup_ms * 1000000ull;
            while (clk_raw() < t_end && !g_stop) {
                work += run_phase((uint64_t)burst_on * 1000000ull, iters, 0, buf, 0, &n_dummy);
                if (clk_raw() >= t_end) break;
                sleep_ns((uint64_t)burst_off * 1000000ull);
            }
        } else {
            work += run_phase((uint64_t)warmup_ms * 1000000ull, iters, 1, buf, cap, &n_warm);
        }
    }

    uint64_t raw_warm_end = clk_raw();
    uint64_t raw_meas_start = 0, cpu_meas_start = 0, raw_meas_end = 0, cpu_meas_end = 0;
    uint64_t mono_meas_start = 0;
    char marks[8192];
    int mlen = 0;
    for (int c = 0; c < cycles && !g_stop; c++) {
        if (idle_ms > 0) sleep_until_mono(clk_mono() + (uint64_t)idle_ms * 1000000ull);
        mono_meas_start = clk_mono();
        uint64_t s0 = clk_raw();
        uint64_t c0 = clk_cpu();
        size_t got = 0;
        work += run_phase((uint64_t)measure_ms * 1000000ull, iters, 1, buf + n_warm + n, cap - n_warm - n, &got);
        n += got;
        uint64_t s1 = clk_raw();
        uint64_t c1 = clk_cpu();
        if (c == 0) { raw_meas_start = s0; cpu_meas_start = c0; }
        raw_meas_end = s1;
        cpu_meas_end = c1;
        mlen += snprintf(marks + mlen, sizeof(marks) - (size_t)mlen,
                         "%d %llu %llu %llu %llu\n", c, (unsigned long long)s0,
                         (unsigned long long)s1, (unsigned long long)c0, (unsigned long long)c1);
    }
    uint64_t raw_end = clk_raw();

    char path[600];
    snprintf(path, sizeof(path), "%s.bin", prefix);
    FILE *fb = fopen(path, "wb");
    if (!fb) { fprintf(stderr, "open %s: %s\n", path, strerror(errno)); free(buf); return 6; }
    if (n) fwrite(buf + n_warm, sizeof(sample_t), n, fb);
    fclose(fb);

    if (warm_prefix) {
        snprintf(path, sizeof(path), "%s.bin", warm_prefix);
        FILE *fw = fopen(path, "wb");
        if (fw) { if (n_warm) fwrite(buf, sizeof(sample_t), n_warm, fw); fclose(fw); }
        snprintf(path, sizeof(path), "%s.meta", warm_prefix);
        FILE *fwm = fopen(path, "w");
        if (fwm) {
            fprintf(fwm, "samples=%llu\n", (unsigned long long)n_warm);
            fprintf(fwm, "warmup_ms=%d\n", warmup_ms);
            fprintf(fwm, "iters_per_sample=%d\n", iters);
            fclose(fwm);
        }
    }
    if (beacon) {
        snprintf(path, sizeof(path), "%s", beacon);
        FILE *fbc = fopen(path, "w");
        if (fbc) {
            fprintf(fbc, "mono_start_ns=%llu\n", (unsigned long long)mono_start);
            fprintf(fbc, "mono_meas_start_ns=%llu\n", (unsigned long long)mono_meas_start);
            fprintf(fbc, "raw_start=%llu\n", (unsigned long long)raw_start);
            fprintf(fbc, "raw_meas_start=%llu\n", (unsigned long long)raw_meas_start);
            fclose(fbc);
        }
    }
    snprintf(path, sizeof(path), "%s.meta", prefix);
    FILE *fm = fopen(path, "w");
    if (!fm) { fprintf(stderr, "open %s: %s\n", path, strerror(errno)); free(buf); return 6; }
    fprintf(fm, "version=%s\n", VERSION);
    fprintf(fm, "id=%s\n", rid);
    fprintf(fm, "label=%s\n", label);
    fprintf(fm, "mode=%s\n", mode);
    fprintf(fm, "cpu=%d\n", cpu);
    fprintf(fm, "got_cpu=%d\n", got_cpu);
    fprintf(fm, "warmup_ms=%d\n", warmup_ms);
    fprintf(fm, "idle_ms=%d\n", idle_ms);
    fprintf(fm, "measure_ms=%d\n", measure_ms);
    fprintf(fm, "burst_on_ms=%d\n", burst_on);
    fprintf(fm, "burst_off_ms=%d\n", burst_off);
    fprintf(fm, "target_sample_us=%llu\n", (unsigned long long)(target_sample_ns / 1000ull));
    fprintf(fm, "iters_per_sample=%d\n", iters);
    fprintf(fm, "calib_iters=%d\n", calib_iters);
    fprintf(fm, "truncated=%d\n", (int)(n >= cap));
    fprintf(fm, "ns_per_iter=%.4f\n", ns_per_iter);
    fprintf(fm, "timer_overhead_min_ns=%llu\n", (unsigned long long)ov_min);
    fprintf(fm, "timer_overhead_avg_ns=%llu\n", (unsigned long long)ov_avg);
    fprintf(fm, "timer_overhead_max_ns=%llu\n", (unsigned long long)ov_max);
    fprintf(fm, "t_real_start=%llu\n", (unsigned long long)t_real0);
    fprintf(fm, "t_real_end=%llu\n", (unsigned long long)(uint64_t)time(NULL));
    fprintf(fm, "raw_start=%llu\n", (unsigned long long)raw_start);
    fprintf(fm, "raw_warm_end=%llu\n", (unsigned long long)raw_warm_end);
    fprintf(fm, "raw_meas_start=%llu\n", (unsigned long long)raw_meas_start);
    fprintf(fm, "raw_meas_end=%llu\n", (unsigned long long)raw_meas_end);
    fprintf(fm, "raw_end=%llu\n", (unsigned long long)raw_end);
    fprintf(fm, "cpu_start=%llu\n", (unsigned long long)cpu_start);
    fprintf(fm, "cpu_meas_start=%llu\n", (unsigned long long)cpu_meas_start);
    fprintf(fm, "cpu_meas_end=%llu\n", (unsigned long long)cpu_meas_end);
    fprintf(fm, "work_total=%llu\n", (unsigned long long)work);
    fprintf(fm, "samples=%llu\n", (unsigned long long)n);
    fprintf(fm, "cycles=%d\n", cycles);
    fprintf(fm, "checksum=%llu\n", (unsigned long long)g_state);
    fclose(fm);
    snprintf(path, sizeof(path), "%s.marks", prefix);
    FILE *fk = fopen(path, "w");
    if (fk) { fputs(marks, fk); fclose(fk); }

    printf("{\"ok\":1,\"samples\":%llu,\"work\":%llu,\"iters\":%d,\"ns_per_iter\":%.4f,\"meas_wall_ns\":%llu,\"meas_cpu_ns\":%llu,\"timer_avg_ns\":%llu,\"checksum\":%llu}\n",
           (unsigned long long)n, (unsigned long long)work, iters, ns_per_iter,
           (unsigned long long)(raw_meas_end - raw_meas_start),
           (unsigned long long)(cpu_meas_end - cpu_meas_start),
           (unsigned long long)ov_avg, (unsigned long long)g_state);
    free(buf);
    return 0;
}