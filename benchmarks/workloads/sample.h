#ifndef BECS_WORKLOAD_SAMPLE_H
#define BECS_WORKLOAD_SAMPLE_H

#include "../reference/protocol.h"
#include <string.h>

typedef struct {
    uint64_t count, sum;
} Total;

typedef struct {
    int64_t setup, edits, steps;
    Total trace[1000];
} Sample;

static void pair_row(uint64_t a, uint64_t b) {
    printf("%" PRIu64 " %" PRIu64 "\n", a, b);
}

static void header(const Sample *sample, const char *name, int n, int ticks) {
    printf("%s %d %d %" PRId64 " %" PRId64 " %" PRId64 "\n",
           name, n, ticks, nanoseconds(sample->setup),
           nanoseconds(sample->edits), nanoseconds(sample->steps));
    for (int t = 0; t < ticks; ++t) {
        pair_row(sample->trace[t].count, sample->trace[t].sum);
    }
}

#endif
