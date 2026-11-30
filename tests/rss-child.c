#define _GNU_SOURCE
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/resource.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

/* Test infrastructure only: fork after this small executable has replaced Python.
 * wait4 reports the program's usage, not the generator's or the compiler's. */
int main(int argc, char **argv) {
    if (argc < 2) {
        fputs("usage: rss-child PROGRAM [ARG ...]\n", stderr);
        return 2;
    }
    struct rusage launcher, usage;
    if (getrusage(RUSAGE_SELF, &launcher) != 0) return 2;
    pid_t child = fork();
    if (child < 0) return 2;
    if (child == 0) {
        execv(argv[1], argv + 1);
        _exit(127);
    }
    int status;
    pid_t result;
    do { result = wait4(child, &status, 0, &usage); }
    while (result < 0 && errno == EINTR);
    if (result != child) return 2;
    int code = WIFEXITED(status) ? WEXITSTATUS(status) :
        WIFSIGNALED(status) ? 128 + WTERMSIG(status) : 2;
    double user = usage.ru_utime.tv_sec + usage.ru_utime.tv_usec / 1000000.0;
    double system = usage.ru_stime.tv_sec + usage.ru_stime.tv_usec / 1000000.0;
    printf("{\"status\":%d,\"peak_rss_bytes\":%lld,"
           "\"launcher_inherited_peak_bytes\":%lld,"
           "\"user_cpu\":%.9f,\"system_cpu\":%.9f}\n",
           code, (long long)usage.ru_maxrss * 1024,
           (long long)launcher.ru_maxrss * 1024, user, system);
    return 0;
}
