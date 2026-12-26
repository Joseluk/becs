// Independent Flecs client for the shared operations in contract.py.
#include <inttypes.h>
#include <stdio.h>
#include <flecs.h>

typedef struct { uint32_t value; } A;
typedef struct { uint32_t value; } B;

static uint32_t draw(uint64_t *state, uint32_t limit) {
    *state = *state * 48271 % 2147483647;
    return (uint32_t)(*state % limit);
}

int main(void) {
    ecs_world_t *world = ecs_init();
    ECS_COMPONENT(world, A);
    ECS_COMPONENT(world, B);
    ECS_TAG(world, Follows);
    ecs_query_t *query = ecs_query(world, {
        .terms = {{.id = ecs_id(A)}, {.id = ecs_id(B), .oper = EcsNot}},
        .cache_kind = EcsQueryCacheAll
    });
    if (!query) return 1;

    ecs_entity_t ids[32];
    for (int i = 0; i < 32; ++i) ids[i] = ecs_new(world);
    uint64_t state = 5831;
    for (int frame = 0; frame < 64; ++frame) {
        for (int step = 0; step < 64; ++step) {
            uint32_t i = draw(&state, 32);
            uint32_t j = (i + 1 + draw(&state, 31)) % 32;
            uint32_t op = draw(&state, 8);
            uint32_t value = 1 + draw(&state, 1000000);
            ecs_entity_t e = ids[i];
            switch (op) {
            case 0:
                ecs_delete(world, e);
                ids[i] = ecs_new(world);
                if (ecs_is_alive(world, e) || !ecs_is_alive(world, ids[i])) return 2;
                break;
            case 1:
            case 2: ecs_set(world, e, A, {value}); break;
            case 3: ecs_set(world, e, B, {value}); break;
            case 4: ecs_remove(world, e, A); break;
            case 5: ecs_remove(world, e, B); break;
            case 6: ecs_add_pair(world, e, Follows, ids[j]); break;
            case 7: ecs_remove_pair(world, e, Follows, ids[j]); break;
            }
        }
        printf("%d %d", frame, ecs_query_count(query).entities);
        for (int i = 0; i < 32; ++i) {
            const A *a = ecs_get(world, ids[i], A);
            const B *b = ecs_get(world, ids[i], B);
            uint32_t edges = 0;
            for (int j = 0; j < 32; ++j) {
                if (ecs_has_pair(world, ids[i], Follows, ids[j])) edges |= UINT32_C(1) << j;
            }
            printf(" %" PRIu32 " %" PRIu32 " %" PRIu32,
                   a ? a->value : 0, b ? b->value : 0, edges);
        }
        puts("");
    }
    ecs_query_fini(query);
    ecs_fini(world);
    return 0;
}
