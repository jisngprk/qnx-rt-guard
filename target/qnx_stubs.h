/*
 * qnx_stubs.h — Linux smoke-test stubs for the QNX Neutrino calls used
 * by rt_watchdog.c. These exist ONLY so the logic compiles and runs on
 * a Linux host without QNX SDP 8.0. They do NOT emulate QNX scheduling,
 * message passing, or ClockCycles() precision. Any timing measured
 * through these stubs is a Linux number, never a QNX number.
 * On real QNX (__QNX__ defined) this header is never included.
 *
 * The message-passing stubs DO exchange real messages: a single-slot
 * rendezvous (mutex + two condition variables) so that a MsgSend in
 * the sensor thread is actually received by MsgReceive in the control
 * thread and answered by MsgReply. That exercises the send/receive/
 * reply sequence and the out-of-order detection; it does not model
 * QNX channels, priorities, or pulse delivery.
 */
#ifndef QNX_STUBS_H
#define QNX_STUBS_H
#ifdef __QNX__
#error "qnx_stubs.h must not be included on QNX"
#endif
#include <stdint.h>
#include <string.h>
#include <pthread.h>

static inline int ChannelCreate(unsigned flags) { (void)flags; return 42; }
static inline void *name_attach(void *dpp, const char *name, unsigned flags) {
    (void)dpp; (void)name; (void)flags; return (void *)0x1;
}
static inline int name_open(const char *name, unsigned flags) {
    (void)name; (void)flags; return 43;
}

/* Single-slot rendezvous for MsgSend / MsgReceive / MsgReply. */
#define _STUB_SLOT_SIZE 512
static pthread_mutex_t _stub_msg_lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t _stub_msg_avail = PTHREAD_COND_INITIALIZER;
static pthread_cond_t _stub_reply_avail = PTHREAD_COND_INITIALIZER;
static unsigned char _stub_msg[_STUB_SLOT_SIZE];
static int _stub_msg_len = 0, _stub_msg_present = 0;
static unsigned char _stub_reply[_STUB_SLOT_SIZE];
static int _stub_reply_len = 0, _stub_reply_present = 0;
static int _stub_next_rcvid = 1;

static inline int MsgSend(int coid, const void *smsg, int sbytes,
                          void *rmsg, int rbytes) {
    (void)coid;
    pthread_mutex_lock(&_stub_msg_lock);
    int n = sbytes < _STUB_SLOT_SIZE ? sbytes : _STUB_SLOT_SIZE;
    memcpy(_stub_msg, smsg, (size_t)n);
    _stub_msg_len = n;
    _stub_msg_present = 1;
    pthread_cond_signal(&_stub_msg_avail);
    while (!_stub_reply_present)
        pthread_cond_wait(&_stub_reply_avail, &_stub_msg_lock);
    int m = rbytes < _stub_reply_len ? rbytes : _stub_reply_len;
    memcpy(rmsg, _stub_reply, (size_t)m);
    _stub_reply_present = 0;
    pthread_mutex_unlock(&_stub_msg_lock);
    return 0;
}

static inline int MsgReceive(int chid, void *msg, int bytes, void *info) {
    (void)chid; (void)info;
    pthread_mutex_lock(&_stub_msg_lock);
    while (!_stub_msg_present)
        pthread_cond_wait(&_stub_msg_avail, &_stub_msg_lock);
    int n = bytes < _stub_msg_len ? bytes : _stub_msg_len;
    memcpy(msg, _stub_msg, (size_t)n);
    _stub_msg_present = 0;
    int rcvid = _stub_next_rcvid++;
    pthread_mutex_unlock(&_stub_msg_lock);
    return rcvid;
}

static inline int MsgReply(int rcvid, int status, const void *msg, int nbytes) {
    (void)rcvid; (void)status;
    pthread_mutex_lock(&_stub_msg_lock);
    int n = nbytes < _STUB_SLOT_SIZE ? nbytes : _STUB_SLOT_SIZE;
    memcpy(_stub_reply, msg, (size_t)n);
    _stub_reply_len = n;
    _stub_reply_present = 1;
    pthread_cond_signal(&_stub_reply_avail);
    pthread_mutex_unlock(&_stub_msg_lock);
    return 0;
}
#endif
