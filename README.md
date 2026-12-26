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

## What it will be

A game world is thousands of things that have some parts in common: a place, a speed, a health bar. An entity
component system keeps each kind of part together in memory, and runs the rules of the game over whole lists of them.

becs is a native implementation in [Blood](https://github.com/anomalyco/blood). It follows [Flecs](https://github.com/SanderMertens/flecs),
and takes ideas from two others:

| From | What |
|---|---|
| [Flecs](https://github.com/SanderMertens/flecs) | archetypes, relations between entities, cached queries and prefabs |
| [Bevy](https://github.com/bevyengine/bevy/tree/main/crates/bevy_ecs) | systems that say what they read and write, and run at the same time when they can |
| [EnTT](https://github.com/skypjack/entt) | sparse sets, for components that come and go often |

## Status

The [identity and lifecycle contract](docs/identity.md) is available to consumers.
The [example](examples/lifecycle) uses only public operations.

It follows [Flecs](https://github.com/SanderMertens/flecs) at v4.2.0, [`6566d4b`](https://github.com/SanderMertens/flecs/commit/6566d4b7bdc597d0b74d5e0a4104d4ae6ac49402).

The plan, in this order:

- [x] **Entities:** [generational ids, recycling and stale reference rejection](docs/identity.md).
- [x] **Storage:** [archetype tables, typed keys, fixed-width records, tags and sparse sets](docs/storage.md).
- [x] **Queries:** [cached tables, borrowed batches, added and changed filters](docs/queries.md).
- [x] **Systems:** [read and write planning, explicit predecessors and serial execution](docs/schedule.md).
- [ ] **Parallel execution:** run disjoint work with a host scheduler and verify results against the serial path.
- [ ] **Relations:** parents, owners and any other pair, and prefabs.
- [ ] **Replays:** the same order on every run for who asks for it, snapshots, and going back to one.
- [x] **No window needed:** a [fixed-step movement example](examples/movement/README.md) with an independent model.

## How we will know that it is right

Check shared behavior against Flecs, document deliberate differences, and compare the same scenes
with Flecs, EnTT and Bevy. Verify the results before comparing timings.
See the [checked comparison runner](benchmarks/reference/README.md).

## The family

Libraries for games in Blood. bworld is built on becs, and each of the others is of use on its own:

| Library | For | State |
|---|---|---|
| [bgpu](https://github.com/Joseluk/bgpu) | graphics | works |
| [bbox3d](https://github.com/Joseluk/bbox3d) | physics | works |
| **becs** | entities and systems | in development |
| [bnav](https://github.com/Joseluk/bnav) | navigation | in planning |
| [bozz](https://github.com/Joseluk/bozz) | animation | in planning |
| [bmeshopt](https://github.com/Joseluk/bmeshopt) | meshes | in planning |
| [bworld](https://github.com/Joseluk/bworld) | large multiplayer worlds | in planning |
| [bnet](https://github.com/Joseluk/bnet) | networking | in planning |
| [baudio](https://github.com/Joseluk/baudio) | audio | in planning |
| [bui](https://github.com/Joseluk/bui) | interfaces | in planning |
| [bfx](https://github.com/Joseluk/bfx) | effects | in planning |

## Contributing

Ideas and corrections to the plan are welcome in the issues. See [CONTRIBUTING.md](CONTRIBUTING.md), and please report
security problems [privately](SECURITY.md).

## License

[MIT](LICENSE). See the [third-party notices](THIRD-PARTY-NOTICES.md) for Flecs.
