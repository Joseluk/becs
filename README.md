<p align="center">
  <img src="assets/cover.svg" width="830" alt="becs: a heart made of boxes, with blood">
</p>

<p align="center">
  <b>An entity component system for games, written in Blood.</b>
</p>

<p align="center">
  <a href="https://github.com/Joseluk/becs/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/Joseluk/becs/ci.yml?branch=main&style=flat-square&label=ci"></a>
  <a href="#status"><img alt="Status: in development" src="https://img.shields.io/badge/status-in_development-636b74?style=flat-square"></a>
  <a href="https://github.com/anomalyco/blood"><img alt="Blood 0.0.23 or later" src="https://img.shields.io/badge/blood-0.0.23%2B-dc1f3a?style=flat-square"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-dc1f3a?style=flat-square"></a>
</p>

## A headless world

becs stores entities, components and relationships in [Blood](https://github.com/anomalyco/blood).
Use the same simulation code in a test, a server or a client. The core has no
window, clock, operating system or graphics dependency.

```blood
namespace demo

test "move by one step" {
    let world = becs.World.new()
    let x = world.register(.Table)
    let speed = world.register(.Table)
    let movers = world.query(becs.Filter.new().with(x).with(speed))
    let .Some(e) = world.spawn() else {
        assert false
        return
    }
    assert world.set(e, x, 12)
    assert world.set(e, speed, 3)

    let n = world.update(movers, x, 256) { batch, mut positions =>
        if batch.column(speed) is .Some(velocities) {
            for i in 0..positions.len() { positions[i] += velocities[i] }
        }
    }
    assert n == 1 && world.get(e, x) == .Some(15)
    assert world.despawn(e) && !world.alive(e)
}
```

Add `Dep { name: "becs" }` to a package in the same workspace as `pkg/becs`.
Start with the [public identity contract](docs/identity.md) and its
[consumer example](examples/lifecycle). A handle carries an index and generation.
Retain both parts and check the owning world before acting on an external reference.

## Run it

Use Blood 0.0.23 and Clang 16 or newer. See the [build notes](CONTRIBUTING.md#build-and-test).

```sh
blood check
blood lint
blood test --release
blood run movement.main --release -- 100000 120
```

The [movement example](examples/movement/README.md) runs 120 fixed steps on
100,000 entities, 75,000 of them moving. The first six output fields describe
the scene and its final state. The last two measure setup and stepping on your
machine. The [comparison runner](benchmarks/reference/README.md) checks
Flecs, EnTT, Bevy and becs against an independent model. See the [raw samples and results](benchmarks/results/README.md).

## Status

The library is in development. Its API can change before a release.

| Milestone | What works | Evidence |
|---|---|---|
| [Identity](docs/identity.md) | Bounded allocation, recycling, stale reference rejection and slot retirement | [Lifecycle tests](pkg/becs/entity_tests.blood) |
| [Storage](docs/storage.md) | Archetypes, prepared spawns, typed keys, multi-word records, tags and paged sparse sets | [Seeded model](pkg/becs/storage/model_tests.blood) |
| [Queries](docs/queries.md) | Cached tables, dense and sparse batches, exclusions, added and changed filters, ordered enumeration | [Query tests](pkg/becs/query/query_tests.blood) |
| [Systems](docs/schedule.md) | Read and write declarations, barriers, serial and pooled execution | [Pooled consumer](examples/lifecycle/stage_tests.blood) |
| [Relations](docs/relations.md) | Multiple targets, exclusive links, acyclic parents, reverse lookup and explicit subtree removal | [Graph tests](pkg/becs/relation/relation_tests.blood) |
| [Prefabs](docs/prefabs.md) | Independent copies of dense and sparse values, excluded from queries by default | [Prefab tests](pkg/becs/prefab_tests.blood) |
| [Replay](docs/replay.md) | FIFO edits, generation checks at flush, in-memory snapshots and restoration | [Movement replay](examples/movement/replay_tests.blood) |

See the [design notes](docs/design.md) for choices inspired by
[Flecs](https://github.com/SanderMertens/flecs), [EnTT](https://github.com/skypjack/entt)
and [Bevy ECS](https://github.com/bevyengine/bevy/tree/main/crates/bevy_ecs).
The [roadmap](docs/roadmap.md) gives the next checks and current limits.

## The family

becs stands on its own. [bworld](https://github.com/Joseluk/bworld) can use
its identity and lifecycle contract without knowing the storage layout.
[bbox3d](https://github.com/Joseluk/bbox3d) handles physics separately.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Please report security problems
[privately](SECURITY.md).

## License

[MIT](LICENSE). See the [third-party notices](THIRD-PARTY-NOTICES.md).
