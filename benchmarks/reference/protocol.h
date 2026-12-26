#ifndef BECS_REFERENCE_PROTOCOL_H
#define BECS_REFERENCE_PROTOCOL_H

#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>

static int32_t argument(const char *s, int32_t max) {
    int32_t value = 0;
    for (; *s; ++s) {
        if (*s < '0' || *s > '9') return 0;
        value = value * 10 + (*s - '0');
        if (value > max) return 0;
    }
    return value;
}

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

static int64_t now(void) {
    LARGE_INTEGER ticks;
    if (!QueryPerformanceCounter(&ticks)) abort();
    return ticks.QuadPart;
}

static int64_t nanoseconds(int64_t ticks) {
    LARGE_INTEGER frequency;
    if (!QueryPerformanceFrequency(&frequency)) abort();
    const int64_t hz = frequency.QuadPart;
    return ticks / hz * 1000000000 + ticks % hz * 1000000000 / hz;
}
#else
#include <time.h>

static int64_t now(void) {
    struct timespec time;
    if (clock_gettime(CLOCK_MONOTONIC, &time)) abort();
    return (int64_t)time.tv_sec * 1000000000 + time.tv_nsec;
}

static int64_t nanoseconds(int64_t ticks) {
    return ticks;
}
#endif

static void report(int32_t n, int32_t t, int32_t matched,
                   int64_t sx, int64_t sy, int64_t squared,
                   int64_t start, int64_t built, int64_t end) {
    printf("%" PRId32 " %" PRId32 " %" PRId32 " %" PRId64 " %" PRId64
           " %" PRId64 " %" PRId64 " %" PRId64 "\n",
           n, t, matched, sx, sy, squared,
           nanoseconds(built - start), nanoseconds(end - built));
}

#endif
