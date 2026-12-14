/* app_server.c -- minimal loopback request server for Phase 11.
 *
 * One TCP connection per request: read 8 bytes, burn a fixed amount of CPU,
 * write 8 bytes back.  Single-threaded, pinned to one CPU, self-attaches to
 * the experiment cgroup.  No logging inside the hot path.
 */
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <sched.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

static volatile sig_atomic_t stop = 0;
static void on_sig(int s) { (void)s; stop = 1; }

__attribute__((noinline)) static uint64_t burn(uint64_t s, long iters) {
    for (long i = 0; i < iters; i++) {
        s ^= s << 13; s ^= s >> 7; s ^= s << 17; s += 0x9E3779B97F4A7C15ull;
    }
    return s;
}

static int attach(const char *cg) {
    char path[512];
    snprintf(path, sizeof(path), "%s/cgroup.procs", cg);
    int fd = open(path, O_WRONLY);
    if (fd < 0) { perror(path); return -1; }
    char b[32];
    int n = snprintf(b, sizeof(b), "%d\n", (int)getpid());
    if (write(fd, b, n) != n) { perror("write cgroup.procs"); close(fd); return -1; }
    close(fd);
    return 0;
}

int main(int argc, char **argv) {
    int port = 9101, cpu = 0;
    long iters = 600000;
    const char *cg = NULL;
    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--port")) port = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--cpu")) cpu = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--iters")) iters = atol(argv[++i]);
        else if (!strcmp(argv[i], "--cgroup")) cg = argv[++i];
    }
    signal(SIGINT, on_sig); signal(SIGTERM, on_sig);
    if (cg && attach(cg) != 0) return 2;
    cpu_set_t set; CPU_ZERO(&set); CPU_SET(cpu, &set);
    sched_setaffinity(0, sizeof(set), &set);

    int srv = socket(AF_INET, SOCK_STREAM, 0);
    int one = 1; setsockopt(srv, SOL_SOCKET, SO_REUSEADDR, &one, sizeof(one));
    struct sockaddr_in a; memset(&a, 0, sizeof(a));
    a.sin_family = AF_INET; a.sin_addr.s_addr = htonl(INADDR_LOOPBACK); a.sin_port = htons(port);
    if (bind(srv, (struct sockaddr *)&a, sizeof(a)) != 0) { perror("bind"); return 3; }
    if (listen(srv, 128) != 0) { perror("listen"); return 3; }
    uint64_t s = 0x243F6A8885A308D3ull;
    long served = 0;
    time_t t_start = time(NULL);
    while (!stop) {
        int c = accept(srv, NULL, NULL);
        if (c < 0) { if (errno == EINTR) continue; break; }
        uint64_t req = 0;
        ssize_t r = recv(c, &req, sizeof(req), MSG_WAITALL);
        if (r == (ssize_t)sizeof(req)) {
            s = burn(s ^ req, iters);
            (void)!send(c, &s, sizeof(s), 0);
            served++;
        }
        close(c);
    }
    close(srv);
    fprintf(stderr, "served=%ld wall=%lds checksum=%llu\n", served, (long)(time(NULL) - t_start),
            (unsigned long long)s);
    return 0;
}
