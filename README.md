<p align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/cover.svg">
    <source media="(max-width: 600px)" srcset="assets/pulse-small.svg">
    <img src="assets/pulse.svg" width="830" alt="becs, a headless ECS for Blood. A heart of 295 simulated cubes beats in sync with its motion trace.">
  </picture>
</p>

<p align="center">
  <b>An entity component system for games and simulations, written in Blood.</b><br>
  Typed components, cached queries and deterministic replay.
</p>

<p align="center">
  <a href="https://github.com/Joseluk/becs/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/Joseluk/becs/ci.yml?branch=main&style=flat-square&label=ci"></a>
  <a href="#status"><img alt="Status: in development" src="https://img.shields.io/badge/status-dev-636b74?style=flat-square"></a>
  <a href="https://github.com/anomalyco/blood"><img alt="Blood 0.0.23" src="https://img.shields.io/badge/blood-0.0.23-dc1f3a?style=flat-square"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-dc1f3a?style=flat-square"></a>
</p>

<p align="center">
  <a href="#benchmarks">Benchmarks</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#platforms">Platforms</a> ·
  <a href="#status">API</a> ·
  <a href="examples/pulse/">Pulse</a>
</p>

## Benchmarks

**90 million position updates in 16.461 ms.** The [movement scene](examples/movement/)
has one million entities. A single thread updates the 750,000 with velocity
for 120 ticks. All four clients produced the same counts, coordinate sums and
sum of squares as the independent model.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="assets/speed-movement-small.svg">
    <img src="assets/speed-movement.svg" width="830" alt="One million entities, 120 ticks. Median step time was 16.461 ms for becs, 27.139 ms for Bevy ECS, 39.186 ms for Flecs and 325.858 ms for EnTT.">
  </picture>
</p>

On this scene, becs delivered **1.65× the throughput of Bevy ECS, 2.38× that of
Flecs and 19.80× that of EnTT**. The bars show updates per second calculated
from the median of five runs. Setup took a separate 50.073 ms for becs.

### What changes with the workload?

becs recorded the lowest median execution time in **all five main cases**
in both series on this host. In the first series at 100,000 entities it
took **19.6% less time than EnTT** for sparse churn and **26.6% less** for
retargeting. The [mixed workloads](benchmarks/workloads/) check the totals
at every tick and compare every final row to an independent model.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="assets/speed-workloads-small.svg">
    <img src="assets/speed-workloads.svg" width="830" alt="Median times for 120 ticks, excluding setup. Sparse churn took 48.715 ms for becs and 60.583 ms for EnTT. Retargeting took 153.871 ms for becs and 209.665 ms for EnTT.">
  </picture>
</p>

These [measurements](benchmarks/results/4686d02/) are from a shared Ryzen 7
9800X3D running Windows 11 with Blood 0.0.23, Flecs 4.2.0, EnTT 3.15.0 and
Bevy ECS 0.18.1. The [repeat](benchmarks/results/4686d02/repeat/) used
the same binaries. Absolute times varied. The million-entity movement
median for becs was 12.534 ms on the repeat.

Setup and scale matter. In the first [million-entity sparse test](benchmarks/results/4686d02/large/sparse.csv),
becs and EnTT each won four of eight rounds. Including setup, EnTT had the
lower median there.

<details>
<summary>What improved in the two high-churn scenes?</summary>

Sparse edits update a pool and its change stamps together. Sparse queries
skip known misses. Busy targets now keep [ordered blocks of sources](docs/relations.md#reading-busy-targets)
so a reverse traversal can read neighbors together. Each line in this
chart connects two runs of the same scene, alternating the starting build.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="assets/speed-churn-small.svg">
    <img src="assets/speed-churn.svg" width="830" alt="In 16 paired rounds per scene, median execution time fell from 80.764 to 49.048 ms for sparse churn and from 242.756 to 132.899 ms for retargeting.">
  </picture>
</p>

These are separate before-and-after runs. The [density tests](examples/probes/README.md#density-and-allocation-costs)
also report the extra memory used for high fan-in.

</details>

<details>
<summary>Inspect all 1,904 samples and reproduce the charts</summary>

The [full report](benchmarks/results/4686d02/README.md) includes setup,
edit and step times, compiler flags, the exact revision and links to the
raw CSVs. The [movement](benchmarks/reference/README.md) and
[mixed-workload](benchmarks/workloads/README.md) runners build the
reference programs on request. The following checks need only Python 3.

```sh
python benchmarks/series.py --check benchmarks/results/4686d02
python benchmarks/series.py --check benchmarks/results/4686d02/repeat
python tools/charts.py --check
```

</details>

## Quick start

Use [Blood 0.0.23](https://github.com/anomalyco/blood#get-started) and
Clang 16 or newer. From the repository root, run the tests and two examples.

```sh
blood check
blood lint
blood test --release
blood run records.main --release
blood run movement.main --release -- 100000 120
```

The movement program prints six deterministic result fields, then setup and
total step time in nanoseconds. See the [build notes](CONTRIBUTING.md#build-and-test).

### Move two coordinates

Add `Dep { name: "becs" }` to a package in the same workspace as `pkg/becs`,
or [install from Git](#install-from-git). CI compiles this example in a
separate project with no host capabilities.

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
[borrow the packed columns](docs/queries.md). Serial schedules live in
`becs`. For [parallel stages](docs/schedule.md#parallel-reads-and-ordered-edits),
add the optional [becs_tasks](pkg/becs_tasks/) adapter.

### Install from Git

This development revision is pinned so the example keeps working as the API
evolves. In a new directory, save the example above as `demo_tests.blood`
alongside the following `package.blood`.

```blood
Package {
    name: "demo"
    src: "."
    deps: [
        Dep {
            name: "becs"
            source: .Git {
                url: "https://github.com/Joseluk/becs.git"
                rev: "ac9fbd7c2043cede25c5237c2ba5c1225a2a68f3"
                path: "pkg/becs"
            }
        }
    ]
    caps: []
}
```

```sh
blood pkg lock
blood test --release
```

Commit the generated lockfile with your application. For an example that
grants scheduler access to just the adapter, see [parallel execution](docs/schedule.md#installing-the-adapter).

## Platforms

The [core package](pkg/becs/) uses no FFI or host capabilities. The examples
provide the clocks, standard streams and C exports they need. The [CI
workflow](.github/workflows/ci.yml) checks the following integration paths.

| Target | Verified path |
|---|---|
| Linux x86-64 | Release suite, reference models, native and WebAssembly checkpoint exchange |
| Windows x86-64 | Native suite, with release and C ABI checks also run locally |
| macOS ARM64 | Release suite on Apple Silicon |
| WebAssembly | Freestanding module with zero host imports, plus WASI movement |
| iOS ARM64 | Device and simulator libraries linked, C movement checks run in the simulator |
| Android ARM64 | NDK shared library linked and exported entry point checked |

See the [platform commands](CONTRIBUTING.md#platform-checks) and the
[verified CI run](https://github.com/Joseluk/becs/actions/runs/52027534520).
Physical Android and iPhone performance remains unmeasured.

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
