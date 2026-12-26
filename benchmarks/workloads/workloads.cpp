#include "sample.h"
#include <entt.hpp>
#include <vector>

using Entity = entt::entity;
struct Word { uint64_t value; };
struct Stamp { uint64_t value; };
template<int B> struct Bit {};

template<class Fn> static void each_bit(Fn visit) {
    visit(Bit<0>{}); visit(Bit<1>{}); visit(Bit<2>{}); visit(Bit<3>{});
    visit(Bit<4>{}); visit(Bit<5>{}); visit(Bit<6>{});
}

static void sparse(int n, int ticks) {
    Sample sample{};
    const auto start = now();
    entt::registry world;
    std::vector<Entity> ids(n);
    for (int i = 0; i < n; ++i) {
        ids[i] = world.create();
        if (i % 16 < 2) world.emplace<Word>(ids[i], i + 1u);
        if (i % 9 < 2) world.emplace<Stamp>(ids[i], 1u);
    }
    auto query = world.view<Word, const Stamp>();
    sample.setup = now() - start;
    for (int t = 0; t < ticks; ++t) {
        const auto begin = now();
        for (int i = t % 16; i < n; i += 16) world.remove<Word>(ids[i]);
        for (int i = (t + 2) % 16; i < n; i += 16) world.emplace<Word>(ids[i], i + t + 2u);
        for (int i = t % 9; i < n; i += 9) world.remove<Stamp>(ids[i]);
        for (int i = (t + 2) % 9; i < n; i += 9) world.emplace<Stamp>(ids[i], t + 2u);
        const auto edited = now();
        Total pass{};
        query.each([&](Word &v, const Stamp &) {
            v.value += t + 1;
            ++pass.count;
            pass.sum += v.value;
        });
        sample.steps += now() - edited;
        sample.edits += edited - begin;
        sample.trace[t] = pass;
    }
    header(&sample, "sparse", n, ticks);
    for (Entity id : ids) {
        if (!world.valid(id)) std::exit(2);
        const auto *v = world.try_get<Word>(id);
        const auto *s = world.try_get<Stamp>(id);
        if ((v && !v->value) || (s && !s->value)) std::exit(2);
        pair_row(v ? v->value : 0, s ? s->value : 0);
    }
}

// Application-maintained index. The displaced source owns the updated slot.
struct Link { Entity target; size_t slot; };
struct Sources { std::vector<Entity> ids; };

static void connect(entt::registry &world, Entity id, Entity target) {
    if (auto *old = world.try_get<Link>(id)) {
        auto &list = world.get<Sources>(old->target).ids;
        list[old->slot] = list.back();
        world.get<Link>(list.back()).slot = old->slot;
        list.pop_back();
    }
    auto &list = world.get<Sources>(target).ids;
    world.emplace_or_replace<Link>(id, target, list.size());
    list.push_back(id);
}

static Entity spawn_target(entt::registry &world, int j) {
    const auto id = world.create();
    world.emplace<Word>(id, j + 1u);
    world.emplace<Sources>(id);
    return id;
}

static void relations(int n, int ticks) {
    Sample sample{};
    const auto start = now();
    entt::registry world;
    Entity targets[64];
    for (int j = 0; j < 64; ++j) targets[j] = spawn_target(world, j);
    std::vector<Entity> ids(n);
    for (int i = 0; i < n; ++i) {
        ids[i] = world.create();
        world.emplace<Word>(ids[i], i + 1u);
        connect(world, ids[i], targets[(i / 8 + 7 * (i % 8)) % 64]);
    }
    sample.setup = now() - start;
    for (int t = 0; t < ticks; ++t) {
        const auto begin = now();
        for (int i = t % 8; i < n; i += 8) {
            connect(world, ids[i], targets[(i / 8 + 7 * t + 1) % 64]);
        }
        const int victim = (13 * t + 1) % 64;
        const Entity old = targets[victim];
        for (Entity id : world.get<Sources>(old).ids) world.remove<Link>(id);
        world.destroy(old);
        targets[victim] = spawn_target(world, victim);
        const auto edited = now();

        Total forward{}, reverse{};
        for (int i = 0; i < n; ++i) {
            if (const auto *link = world.try_get<Link>(ids[i])) {
                ++forward.count;
                forward.sum += (i + 1) * world.get<Word>(link->target).value;
            }
        }
        for (int j = 0; j < 64; ++j) {
            for (Entity id : world.get<Sources>(targets[j]).ids) {
                ++reverse.count;
                reverse.sum += (j + 1) * world.get<Word>(id).value;
            }
        }
        sample.steps += now() - edited;
        sample.edits += edited - begin;
        if (world.valid(old) || forward.count != reverse.count || forward.sum != reverse.sum)
            std::exit(2);
        sample.trace[t] = forward;
    }
    std::vector<int> incoming(n);
    for (int j = 0; j < 64; ++j) {
        if (world.get<Word>(targets[j]).value != j + 1u) std::exit(2);
        size_t slot = 0;
        for (Entity id : world.get<Sources>(targets[j]).ids) {
            const auto i = world.get<Word>(id).value - 1;
            const auto *link = world.try_get<Link>(id);
            if (i >= ids.size() || ids[i] != id || incoming[i] ||
                !link || link->slot != slot++) std::exit(2);
            incoming[i] = j + 1;
        }
    }
    header(&sample, "relations", n, ticks);
    for (int i = 0; i < n; ++i) {
        if (world.get<Word>(ids[i]).value != i + 1u) std::exit(2);
        const auto *link = world.try_get<Link>(ids[i]);
        const auto key = link ? world.get<Word>(link->target).value : 0;
        if (link && (!key || key > 64 || targets[key - 1] != link->target)) std::exit(2);
        pair_row(key, incoming[i]);
    }
}

static void fragmented(int n, int ticks) {
    Sample sample{};
    const auto start = now();
    entt::registry world;
    std::vector<Entity> ids(n);
    for (int i = 0; i < n; ++i) {
        ids[i] = world.create();
        world.emplace<Word>(ids[i], i + 1u);
        each_bit([&]<int B>(Bit<B>) {
            if (i & (1 << B)) world.emplace<Bit<B>>(ids[i]);
        });
    }
    auto query = world.view<Word, const Bit<0>>(entt::exclude<Bit<1>>);
    sample.setup = now() - start;
    for (int t = 0; t < ticks; ++t) {
        const auto begin = now();
        Total pass{};
        query.each([&](Word &word) {
            word.value += t + 1;
            ++pass.count;
            pass.sum += word.value;
        });
        sample.steps += now() - begin;
        sample.trace[t] = pass;
    }
    header(&sample, "fragmented", n, ticks);
    for (Entity id : ids) {
        int mask = 0;
        each_bit([&]<int B>(Bit<B>) {
            if (world.all_of<Bit<B>>(id)) mask |= 1 << B;
        });
        pair_row(world.get<Word>(id).value, mask);
    }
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
