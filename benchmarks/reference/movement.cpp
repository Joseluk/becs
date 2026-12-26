#include "protocol.h"
#include <entt.hpp>

struct Position { int32_t x, y; };
struct Velocity { int32_t dx, dy; };

int main(int argc, char **argv) {
    if (argc != 3) return 1;
    const int32_t n = argument(argv[1], 1000000);
    const int32_t t = argument(argv[2], 10000);
    if (!n || !t) return 1;

    const int64_t start = now();
    entt::registry world;
    for (int32_t i = 0; i < n; ++i) {
        const auto entity = world.create();
        world.emplace<Position>(entity, i % 1024, i % 257);
        if (i % 4 != 0) {
            world.emplace<Velocity>(entity, i % 7 - 3, i % 11 - 5);
        }
    }
    auto movers = world.view<Position, const Velocity>();
    const int64_t built = now();
    for (int32_t tick = 0; tick < t; ++tick) {
        movers.each([](Position &p, const Velocity &v) {
            p.x += v.dx;
            p.y += v.dy;
        });
    }
    const int64_t end = now();

    int32_t matched = 0;
    movers.each([&](const Position &, const Velocity &) { ++matched; });
    int64_t sx = 0, sy = 0, squared = 0;
    int32_t count = 0;
    world.view<const Position>().each([&](const Position &p) {
        const int64_t x = p.x, y = p.y;
        sx += x;
        sy += y;
        squared += x * x + y * y;
        ++count;
    });
    if (count != n) return 1;
    report(n, t, matched, sx, sy, squared, start, built, end);
}
