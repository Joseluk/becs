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
Use the same simulation in a test, a server or a client. The core provides
no host services and depends on no window, clock or graphics API.

## Move two coordinates

Add `Dep { name: "becs" }` to a package in the same workspace as `pkg/becs`.
This example is compiled and tested as a separate consumer in CI.

```blood
namespace demo

@derive(Copy, becs.Record)
priv struct Vector {
    x: i32
    y: i32
}

test "move by one step" {
    let world = becs.World.new()
    let position = world.record<Vector>(.Table)
    let velocity = world.record<Vector>(.Table)
    let moving = world.query(becs.Filter.new().with(velocity.component()))

    let .Some(e) = world.spawn() else {
        assert false
        return
    }
    assert position.set(mut world, e, Vector { x: 12, y: 7 })
    assert velocity.set(mut world, e, Vector { x: 3, y: -2 })

    let n = position.update(mut world, moving, 256) { batch, row, mut p =>
        if batch.record(row, velocity) is .Some(v) {
            p.x += v.x
            p.y += v.y
        }
    }
    let .Some(p) = position.get(world, e) else {
        assert false
        return
    }
    assert n == 1 && p.x == 15 && p.y == 5
    assert world.despawn(e) && !world.alive(e)
}
```

Registration creates distinct keys even when two components share a type.
A query caches matching tables. An update visits only matches with the
requested output. [Typed records](docs/records.md) use one word per derived
field. For compact representations, use a custom codec or
[borrow the packed columns](docs/queries.md).

## Run it

Use Blood 0.0.23 and Clang 16 or newer. See the [build notes](CONTRIBUTING.md#build-and-test).

```sh
blood check
blood lint
blood test --release
blood run records.main --release
blood run movement.main --release -- 100000 120
```

The [movement example](examples/movement/README.md) runs 120 fixed steps on
100,000 entities, 75,000 of them moving. The first six output fields describe
the scene and its final state. The last two measure setup and stepping on your
machine. The [comparison clients](benchmarks/workloads/README.md) also exercise
frequent sparse edits, retargeting with reverse lookup, and 128 archetypes.
The [recorded samples](benchmarks/results/9106389/README.md) include all
four implementations, with tradeoffs and instructions for independent checks.

## Status

The library is in development. Its API can change before a release.

| Task | API and design | Example or test |
|---|---|---|
| Keep an entity reference | [Generation, recycling and slot retirement](docs/identity.md) | [Consumer](examples/lifecycle/lifecycle_tests.blood) |
| Define and spawn data | [Typed records](docs/records.md), [packed layouts and sparse sets](docs/storage.md) | [Two typed outputs](examples/records/coordinated_tests.blood) |
| Edit several components | [Validated single and bulk patches](docs/patches.md) | [130 keys in one move](pkg/becs/storage/patch_tests.blood) |
| Find and update matches | [Dense and sparse batches, alternatives, changes and canonical order](docs/queries.md) | [Selective query workloads](examples/probes/README.md) |
| Keep an external index current | [Bounded removal history and independent cursors](docs/removals.md) | [Projection](examples/lifecycle/projection_tests.blood) |
| Schedule work | [Access declarations, barriers, serial and pooled execution](docs/schedule.md) | [Pooled consumer](examples/lifecycle/stage_tests.blood) |
| Connect entities | [Multiple targets, exclusive links, tree walks and reverse lookup](docs/relations.md) | [Graph model](pkg/becs/relation/relation_tests.blood) |
| Instantiate defaults | [Independent prefab and subtree copies](docs/prefabs.md) | [Subtree tests](pkg/becs/prefab_tree_tests.blood) |
| Defer edits or rewind | [Command buffers and in-memory snapshots](docs/replay.md) | [Movement replay](examples/movement/replay_tests.blood) |
| Save and exchange state | [Bounded, versioned binary checkpoints](docs/checkpoints.md) | [Native and WebAssembly exchange](examples/checkpoint/exchange.py) |
| Manage capacity | [Inspect, trim, compact and prune](docs/memory.md) | [Unload and refill](examples/probes/memory.blood) |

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
