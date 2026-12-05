/* Copy of research/circuit/repetition/fakepid.c for the race-order campaign, with one addition: the first time the
 * simulator calls getpid() with FAKEPID set, the shim writes "SHIM getpid FAKEPID=<n>" to stderr, so that the session
 * log records the value the simulator actually received. ngspice 42 seeds its trnoise generator from getpid(). */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <sys/types.h>

static int told = 0;

pid_t getpid(void)
{
    const char *s = getenv("FAKEPID");
    if (s) {
        pid_t v = (pid_t) atoi(s);
        if (!told) {
            told = 1;
            fprintf(stderr, "SHIM getpid FAKEPID=%d\n", (int) v);
            fflush(stderr);
        }
        return v;
    }
    return (pid_t) syscall(SYS_getpid);
}
