#include "protocol.h"
#include <flecs.h>

typedef struct { int32_t x, y; } Position;
typedef struct { int32_t dx, dy; } Velocity;

int main(int argc, char **argv) {
    if (argc != 3) return 1;
    const int32_t n = argument(argv[1], 1000000);
    const int32_t t = argument(argv[2], 10000);
    if (!n || !t) return 1;

    const int64_t start = now();
    ecs_world_t *world = ecs_init();
    ECS_COMPONENT(world, Position);
    ECS_COMPONENT(world, Velocity);
    for (int32_t i = 0; i < n; ++i) {
        if (i % 4 == 0) {
            ecs_insert(world, ecs_value(Position, {i % 1024, i % 257}));
        } else {
            ecs_insert(world, ecs_value(Position, {i % 1024, i % 257}),
                       ecs_value(Velocity, {i % 7 - 3, i % 11 - 5}));
        }
    }
    ecs_query_t *movers = ecs_query(world, {
        .terms = {{.id = ecs_id(Position), .inout = EcsInOut},
                  {.id = ecs_id(Velocity), .inout = EcsIn}},
        .cache_kind = EcsQueryCacheAll
    });
    if (!movers) return 1;
    const int64_t built = now();
    for (int32_t tick = 0; tick < t; ++tick) {
        ecs_iter_t it = ecs_query_iter(world, movers);
        while (ecs_query_next(&it)) {
            Position *p = ecs_field(&it, Position, 0);
            const Velocity *v = ecs_field(&it, Velocity, 1);
            for (int32_t j = 0; j < it.count; ++j) {
                p[j].x += v[j].dx;
                p[j].y += v[j].dy;
            }
        }
    }
    const int64_t end = now();

    const int32_t matched = ecs_query_count(movers).entities;
    int64_t sx = 0, sy = 0, squared = 0;
    int32_t count = 0;
    ecs_iter_t it = ecs_each(world, Position);
    while (ecs_each_next(&it)) {
        const Position *p = ecs_field(&it, Position, 0);
        for (int32_t j = 0; j < it.count; ++j) {
            const int64_t x = p[j].x, y = p[j].y;
            sx += x;
            sy += y;
            squared += x * x + y * y;
        }
        count += it.count;
    }
    ecs_query_fini(movers);
    ecs_fini(world);
    if (count != n) return 1;
    report(n, t, matched, sx, sy, squared, start, built, end);
    return 0;
}
