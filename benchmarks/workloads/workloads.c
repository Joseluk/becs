#include "sample.h"
#include <flecs.h>

typedef struct { uint64_t value; } Word;
typedef struct { uint64_t value; } Stamp;

static void sparse(int n, int ticks) {
    Sample sample = {0};
    const int64_t start = now();
    ecs_world_t *world = ecs_init();
    ECS_COMPONENT(world, Word);
    ECS_COMPONENT(world, Stamp);
    ecs_add_id(world, ecs_id(Word), EcsSparse);
    ecs_add_id(world, ecs_id(Stamp), EcsSparse);
    ecs_entity_t *ids = malloc(n * sizeof(*ids));
    if (!ids) exit(2);
    for (int i = 0; i < n; ++i) {
        ids[i] = ecs_new(world);
        if (i % 16 < 2) ecs_set(world, ids[i], Word, {i + 1});
        if (i % 9 < 2) ecs_set(world, ids[i], Stamp, {1});
    }
    ecs_query_t *query = ecs_query(world, {
        .terms = {{.id = ecs_id(Word), .inout = EcsInOut},
                  {.id = ecs_id(Stamp), .inout = EcsInOutNone}},
        .cache_kind = EcsQueryCacheAuto
    });
    if (!query) exit(2);
    sample.setup = now() - start;
    for (int t = 0; t < ticks; ++t) {
        const int64_t begin = now();
        for (int i = t % 16; i < n; i += 16) ecs_remove(world, ids[i], Word);
        for (int i = (t + 2) % 16; i < n; i += 16) ecs_set(world, ids[i], Word, {i + t + 2});
        for (int i = t % 9; i < n; i += 9) ecs_remove(world, ids[i], Stamp);
        for (int i = (t + 2) % 9; i < n; i += 9) ecs_set(world, ids[i], Stamp, {t + 2});
        const int64_t edited = now();
        Total pass = {0};
        ecs_iter_t it = ecs_query_iter(world, query);
        while (ecs_query_next(&it)) {
            for (int i = 0; i < it.count; ++i) {
                Word *v = ecs_field_at(&it, Word, 0, i);
                v->value += t + 1;
                pass.sum += v->value;
            }
            pass.count += it.count;
        }
        sample.steps += now() - edited;
        sample.edits += edited - begin;
        sample.trace[t] = pass;
    }
    header(&sample, "sparse", n, ticks);
    for (int i = 0; i < n; ++i) {
        if (!ecs_is_alive(world, ids[i])) exit(2);
        const Word *v = ecs_get(world, ids[i], Word);
        const Stamp *s = ecs_get(world, ids[i], Stamp);
        if ((v && !v->value) || (s && !s->value)) exit(2);
        pair_row(v ? v->value : 0, s ? s->value : 0);
    }
    ecs_query_fini(query);
    ecs_fini(world);
    free(ids);
}

static void relations(int n, int ticks) {
    Sample sample = {0};
    const int64_t start = now();
    ecs_world_t *world = ecs_init();
    ECS_COMPONENT(world, Word);
    ECS_TAG(world, Follows);
    ecs_add_id(world, Follows, EcsExclusive);
    ecs_add_pair(world, Follows, EcsOnDeleteTarget, EcsRemove);
    ecs_entity_t targets[64];
    for (int j = 0; j < 64; ++j) targets[j] = ecs_insert(world, ecs_value(Word, {j + 1}));
    ecs_entity_t *ids = malloc(n * sizeof(*ids));
    if (!ids) exit(2);
    for (int i = 0; i < n; ++i) {
        ids[i] = ecs_insert(world, ecs_value(Word, {i + 1}));
        ecs_add_pair(world, ids[i], Follows, targets[(i / 8 + 7 * (i % 8)) % 64]);
    }
    sample.setup = now() - start;
    for (int t = 0; t < ticks; ++t) {
        const int64_t begin = now();
        for (int i = t % 8; i < n; i += 8) {
            ecs_add_pair(world, ids[i], Follows, targets[(i / 8 + 7 * t + 1) % 64]);
        }
        const int victim = (13 * t + 1) % 64;
        const ecs_entity_t old = targets[victim];
        ecs_delete(world, old);
        targets[victim] = ecs_insert(world, ecs_value(Word, {victim + 1}));
        const int64_t edited = now();

        Total forward = {0}, reverse = {0};
        for (int i = 0; i < n; ++i) {
            const ecs_entity_t target = ecs_get_target(world, ids[i], Follows, 0);
            if (target) {
                ++forward.count;
                forward.sum += (i + 1) * ecs_get(world, target, Word)->value;
            }
        }
        for (int j = 0; j < 64; ++j) {
            ecs_iter_t it = ecs_each_pair(world, Follows, targets[j]);
            while (ecs_each_next(&it)) {
                for (int k = 0; k < it.count; ++k) {
                    reverse.sum += (j + 1) * ecs_get(world, it.entities[k], Word)->value;
                }
                reverse.count += it.count;
            }
        }
        sample.steps += now() - edited;
        sample.edits += edited - begin;
        if (ecs_is_alive(world, old) || forward.count != reverse.count || forward.sum != reverse.sum)
            exit(2);
        sample.trace[t] = forward;
    }
    int *incoming = calloc(n, sizeof(*incoming));
    if (!incoming) exit(2);
    for (int j = 0; j < 64; ++j) {
        if (ecs_get(world, targets[j], Word)->value != j + 1u) exit(2);
        ecs_iter_t it = ecs_each_pair(world, Follows, targets[j]);
        while (ecs_each_next(&it)) {
            for (int k = 0; k < it.count; ++k) {
                const uint64_t i = ecs_get(world, it.entities[k], Word)->value - 1;
                if (i >= (uint64_t)n || ids[i] != it.entities[k] || incoming[i]) exit(2);
                incoming[i] = j + 1;
            }
        }
    }
    header(&sample, "relations", n, ticks);
    for (int i = 0; i < n; ++i) {
        if (ecs_get(world, ids[i], Word)->value != i + 1u) exit(2);
        const ecs_entity_t target = ecs_get_target(world, ids[i], Follows, 0);
        const uint64_t key = target ? ecs_get(world, target, Word)->value : 0;
        if (target && (!key || key > 64 || targets[key - 1] != target)) exit(2);
        pair_row(key, incoming[i]);
    }
    ecs_fini(world);
    free(incoming);
    free(ids);
}

static void fragmented(int n, int ticks) {
    Sample sample = {0};
    const int64_t start = now();
    ecs_world_t *world = ecs_init();
    ECS_COMPONENT(world, Word);
    ecs_entity_t bits[7];
    for (int b = 0; b < 7; ++b) bits[b] = ecs_new(world);
    ecs_entity_t *ids = malloc(n * sizeof(*ids));
    if (!ids) exit(2);
    for (int i = 0; i < n; ++i) {
        ids[i] = ecs_insert(world, ecs_value(Word, {i + 1}));
        for (int b = 0; b < 7; ++b) {
            if (i & (1 << b)) ecs_add_id(world, ids[i], bits[b]);
        }
    }
    ecs_query_t *query = ecs_query(world, {
        .terms = {{.id = ecs_id(Word), .inout = EcsInOut}, {.id = bits[0]},
                  {.id = bits[1], .oper = EcsNot}},
        .cache_kind = EcsQueryCacheAll
    });
    if (!query) exit(2);
    sample.setup = now() - start;
    for (int t = 0; t < ticks; ++t) {
        const int64_t begin = now();
        Total pass = {0};
        ecs_iter_t it = ecs_query_iter(world, query);
        while (ecs_query_next(&it)) {
            Word *words = ecs_field(&it, Word, 0);
            for (int i = 0; i < it.count; ++i) {
                words[i].value += t + 1;
                pass.sum += words[i].value;
            }
            pass.count += it.count;
        }
        sample.steps += now() - begin;
        sample.trace[t] = pass;
    }
    header(&sample, "fragmented", n, ticks);
    for (int i = 0; i < n; ++i) {
        int mask = 0;
        for (int b = 0; b < 7; ++b) {
            if (ecs_has_id(world, ids[i], bits[b])) mask |= 1 << b;
        }
        pair_row(ecs_get(world, ids[i], Word)->value, mask);
    }
    ecs_query_fini(query);
    ecs_fini(world);
    free(ids);
}

int main(int argc, char **argv) {
    if (argc != 4) return 1;
    const int n = argument(argv[2], 1000000);
    const int ticks = argument(argv[3], 1000);
    if (!n || !ticks) return 1;
    if (!strcmp(argv[1], "sparse")) sparse(n, ticks);
    else if (!strcmp(argv[1], "relations")) relations(n, ticks);
    else if (!strcmp(argv[1], "fragmented")) fragmented(n, ticks);
    else return 1;
    return fflush(stdout) == EOF;
}
