// The generated header locks this consumer to the actual static library ABI.
#include "movement.h"
#include <inttypes.h>
#include <stdio.h>

static int check(uint32_t n, uint32_t ticks, int64_t expected) {
    const int64_t result = becs_motion_squared(n, ticks);
    const int32_t trap = blood_last_trap_code();
    if (result != expected || trap != 0) {
        fprintf(stderr, "Input %" PRIu32 " %" PRIu32 " returned %" PRId64
                ", expected %" PRId64 ", trap %" PRId32 "\n", n, ticks, result, expected, trap);
        return 1;
    }
    return 0;
}

int main(void) {
    blood_thread_enter();
    const int failed = check(0, 1, -1) || check(5, 2, 116) ||
        check(1025, 7, 380211784) || check(100000, 120, INT64_C(52075383449));
    blood_thread_leave();
    if (!failed) puts("Movement C ABI checks passed.");
    return failed;
}
