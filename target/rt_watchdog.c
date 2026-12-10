/*
 * rt_watchdog.c — QNX 8.0 target-side watchdog agent.
 *
 * Runs ON QNX 8.0 (QEMU x86_64 or Raspberry Pi 5). It is the agent the
 * host tool (qrtguard) reasons about:
 *   - a high-priority sensor thread (prio 30) sampling on a 1 ms period
 *     using ClockCycles() for nanosecond-grade timestamps;
 *   - a control thread (prio 20) that is the message-passing SERVER:
 *     ChannelCreate + name_attach("rt_watchdog"), then MsgReceive /
 *     MsgReply for every sample — the QNX-specific technology this
 *     submission demonstrates;
 *   - the sensor thread is the CLIENT: name_open("rt_watchdog") then
 *     MsgSend per sample, and it counts late/out-of-order replies;
 *   - a low-priority logger thread (prio 10) sharing dose_mutex with
 *     priority inheritance (PTHREAD_PRIO_INHERIT), so a priority
 *     inversion is bounded by the critical section instead of unbounded.
 *
 * Build on QNX (verified path — needs QNX SDP 8.0, see README):
 *     source ~/qnx800/qnxsdp-env.sh
 *     qcc -Vgcc_ntox86_64 -o rt_watchdog rt_watchdog.c -lsocket
 *
 * Build on Linux for a logic smoke test (stubs in qnx_stubs.h map the
 * QNX calls onto POSIX, including a single-slot rendezvous that makes
 * MsgSend/MsgReceive/MsgReply actually exchange messages; timing
 * numbers from this build are NOT QNX numbers and must not be quoted
 * as such):
 *     gcc -Wall -Wextra -I. -o rt_watchdog_linux rt_watchdog.c -lpthread
 *
 * STATUS (honest): qcc compile + QEMU run are NOT yet verified in this
 * workspace — they need a myQNX account + QNX SDP 8.0 download, which
 * only Park can provision (see RESEARCH.md, "Park 직접 단계").
 * The Linux smoke-test build below is verified; the QNX build is
 * written against the SDP 8.0 headers and flagged for verification.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <errno.h>

#ifdef __QNX__
#include <sys/neutrino.h>
#include <sys/netmgr.h>
#include <sys/dispatch.h>
#else
#include "qnx_stubs.h"  /* Linux smoke-test stubs — NOT QNX behaviour */
#endif
#include <pthread.h>
#include <sched.h>
#include <time.h>
#include <unistd.h>

#define SENSOR_PRIO   30
#define CONTROL_PRIO  20
#define LOGGER_PRIO   10
#define PERIOD_NS     1000000L   /* 1 ms sensor period */
#define N_SAMPLES     200
#define WATCHDOG_NAME "rt_watchdog"

typedef struct {
    uint64_t cycles;      /* ClockCycles() at sample time */
    uint64_t seq;
    int      value;       /* simulated pressure reading */
} sample_msg_t;

typedef struct {
    uint64_t seq;
    int      verdict;     /* 0 ok, 1 out-of-order sample */
    int64_t  jitter_ns;   /* reserved: server-side, currently 0 */
} verdict_msg_t;

static pthread_mutex_t dose_mutex;
static volatile int stop_flag = 0;
static uint64_t max_jitter_ns = 0;
static int late_replies = 0;

static uint64_t now_cycles(void) {
#ifdef __QNX__
    return ClockCycles();
#else
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ull + (uint64_t)ts.tv_nsec;
#endif
}

/* --- sensor thread: highest priority, 1 ms periodic, MsgSend client - */
static void *sensor_thread(void *arg) {
    (void)arg;
    /* The server (control thread) attaches the name; retry until it is up. */
    int coid = -1;
    for (int i = 0; i < 500 && coid == -1; i++) {
        coid = name_open(WATCHDOG_NAME, 0);
        if (coid == -1) {
            struct timespec wait = {0, 10 * 1000 * 1000}; /* 10 ms */
            nanosleep(&wait, NULL);
        }
    }
    if (coid == -1) { perror("name_open"); return NULL; }
    struct timespec next;
    clock_gettime(CLOCK_MONOTONIC, &next);
    uint64_t prev_t0 = 0;
    for (uint64_t seq = 0; seq < N_SAMPLES && !stop_flag; seq++) {
        uint64_t t0 = now_cycles();
        if (prev_t0 != 0) {
            int64_t jitter = (int64_t)(t0 - prev_t0) - PERIOD_NS;
            if (jitter < 0) jitter = -jitter;
            if ((uint64_t)jitter > max_jitter_ns) max_jitter_ns = (uint64_t)jitter;
        }
        prev_t0 = t0;
        /* simulated sensor read, protected by the shared mutex */
        pthread_mutex_lock(&dose_mutex);
        int value = (int)(seq % 1000);          /* placeholder for ADC read */
        struct timespec hold = {0, 50 * 1000};  /* 50 us critical section */
        nanosleep(&hold, NULL);
        pthread_mutex_unlock(&dose_mutex);
        /* hand the sample to control via QNX native message passing */
        sample_msg_t msg = { .cycles = t0, .seq = seq, .value = value };
        verdict_msg_t reply;
        if (MsgSend(coid, &msg, sizeof msg, &reply, sizeof reply) == -1) {
            perror("MsgSend");
            break;
        }
        if (reply.verdict != 0) late_replies++;
        /* period enforcement: sleep until next release */
        next.tv_nsec += PERIOD_NS;
        if (next.tv_nsec >= 1000000000L) { next.tv_nsec -= 1000000000L; next.tv_sec++; }
        clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &next, NULL);
    }
    printf("sensor: %d samples sent via MsgSend, max period jitter %llu ns, "
           "late replies %d\n",
           N_SAMPLES, (unsigned long long)max_jitter_ns, late_replies);
    return NULL;
}

/* --- control thread: message-passing server, dose computation -------- */
static void *control_thread(void *arg) {
    (void)arg;
    int chid = ChannelCreate(0);
    if (chid == -1) { perror("ChannelCreate"); return NULL; }
    if (name_attach(NULL, WATCHDOG_NAME, 0) == NULL) {
        perror("name_attach"); return NULL;
    }
    uint64_t expected_seq = 0;
    int received = 0;
    for (int i = 0; i < N_SAMPLES && !stop_flag; i++) {
        sample_msg_t msg;
        int rcvid = MsgReceive(chid, &msg, sizeof msg, NULL);
        if (rcvid == -1) { perror("MsgReceive"); break; }
        received++;
        /* dose computation, protected by the shared mutex */
        pthread_mutex_lock(&dose_mutex);
        struct timespec work = {0, 600 * 1000}; /* 600 us dose computation */
        nanosleep(&work, NULL);
        pthread_mutex_unlock(&dose_mutex);
        verdict_msg_t reply = { .seq = msg.seq,
                                .verdict = (msg.seq != expected_seq) ? 1 : 0,
                                .jitter_ns = 0 };
        expected_seq = msg.seq + 1;
        if (MsgReply(rcvid, 0, &reply, sizeof reply) == -1) {
            perror("MsgReply");
            break;
        }
    }
    printf("control: received %d samples via MsgReceive, replied %d verdicts\n",
           received, received);
    return NULL;
}

/* --- logger thread: lowest priority, shares the mutex ---------------- */
static void *logger_thread(void *arg) {
    (void)arg;
    for (int i = 0; i < 20 && !stop_flag; i++) {
        pthread_mutex_lock(&dose_mutex);
        struct timespec w = {0, 800 * 1000};    /* 800 us telemetry write */
        nanosleep(&w, NULL);
        pthread_mutex_unlock(&dose_mutex);
        struct timespec rest = {0, 1200 * 1000};
        nanosleep(&rest, NULL);
    }
    printf("logger: done\n");
    return NULL;
}

static int spawn(pthread_t *t, int prio, void *(*fn)(void *)) {
    pthread_attr_t attr;
    struct sched_param param;
    pthread_attr_init(&attr);
    pthread_attr_setinheritsched(&attr, PTHREAD_EXPLICIT_SCHED);
    pthread_attr_setschedpolicy(&attr, SCHED_FIFO);
    param.sched_priority = prio;
    pthread_attr_setschedparam(&attr, &param);
    int rc = pthread_create(t, &attr, fn, NULL);
    pthread_attr_destroy(&attr);
    return rc;
}

static int spawn_or_fallback(pthread_t *t, int prio, void *(*fn)(void *)) {
    /* SCHED_FIFO at a QNX-style priority needs privileges on Linux.
       If the RT spawn fails, fall back to a normal thread so the
       Linux smoke test still exercises the logic (never join a
       thread that was never created). */
    if (spawn(t, prio, fn) == 0) return 0;
    return pthread_create(t, NULL, fn, NULL);
}

int main(void) {
    pthread_mutexattr_t mattr;
    pthread_mutexattr_init(&mattr);
    /* Priority inheritance: the QNX mutex protocol that bounds inversion. */
    pthread_mutexattr_setprotocol(&mattr, PTHREAD_PRIO_INHERIT);
    pthread_mutex_init(&dose_mutex, &mattr);

    pthread_t sensor, control, logger;
    /* Control first: it owns the channel + name the sensor connects to. */
    spawn_or_fallback(&control, CONTROL_PRIO, control_thread);
    spawn_or_fallback(&sensor, SENSOR_PRIO, sensor_thread);
    spawn_or_fallback(&logger, LOGGER_PRIO, logger_thread);
    pthread_join(sensor, NULL);
    stop_flag = 1;
    pthread_join(control, NULL);
    pthread_join(logger, NULL);
    printf("rt_watchdog: max sensor period jitter %llu ns, late replies %d "
           "(QNX target: see README)\n",
           (unsigned long long)max_jitter_ns, late_replies);
    return 0;
}
