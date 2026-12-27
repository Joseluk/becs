# Design and scope

becs is a native Blood implementation. The public boundary is a small set of
world-local handles and borrowed slices. No package in the core needs a host
layer to create, query or advance a world. The optional `becs_tasks` adapter
uses the host task layer for parallel reads. Clocks, I/O and timing live in the examples.

## Choosing the contracts

| Area | Reference | Choice in becs |
|---|---|---|
| Identity | [Flecs recycling](https://www.flecs.dev/flecs/EntitiesComponents.html) | Two nonzero 32-bit parts. Retire at the last generation. Never infer identity from a table row. |
| Dense access | [Flecs archetypes and cached queries](https://www.flecs.dev/flecs/Queries.html) | Intern sorted table signatures. Cache table IDs and borrow contiguous slices. Split runs at row-level filter failures. |
| Frequent edits | [EnTT storage](https://github.com/skypjack/entt/wiki/Entity-Component-System) and [Bevy storage types](https://docs.rs/bevy_ecs/0.18.1/bevy_ecs/component/enum.StorageType.html) | Choose a paged sparse index per component when table migration would be costly. The packed side can move. A component address is never an ID. |
| Relations | [Flecs pairs and fragmentation](https://www.flecs.dev/flecs/Relationships.html) | Index full endpoint identities in both directions. Keep targets out of table signatures. A query returns each source once. |
| Scheduling | [Bevy system access](https://docs.rs/bevy_ecs/0.18.1/bevy_ecs/) | Accept explicit read and write keys. Order conflicting systems by registration and allow explicit predecessors. |
| Prefabs | [Flecs instantiation](https://www.flecs.dev/flecs/PrefabsManual.html) | Copy values into independent instances. Leave relationships and inheritance decisions to the caller. |

The pinned Flecs reference is [v4.2.0 at 6566d4b](https://github.com/SanderMertens/flecs/commit/6566d4b7bdc597d0b74d5e0a4104d4ae6ac49402).
The [external clients](../benchmarks/reference/README.md) pin the other libraries
and check shared behavior. None is a dependency of the Blood package.

## Memory and iteration

An archetype key is the sorted list of table components. No fixed number of
mask bits limits a world to 32 or 64 component types. Columns store fixed-width
records in units of 64 bits. This gives batches a common representation without
type erasure via raw pointers. It also makes encoding larger records explicit.
A `Key<T>` pairs a one-word encoding with a type. Variable-size data stays with
the application.

`@derive(becs.Record)` generates a checked multi-word codec for an owned
struct. A typed key can bind to an existing registration after loading.
The application still determines the schema and the interpretation of
equally wide fields.

A dense-only query usually touches fewer rows than an entity-by-entity check.
Its cost includes the matching 64-table masks. The occupancy mask skips
the rows and column descriptors of empty tables. Sparse terms,
version filters and pairs add per-row work. For a known target, reverse
adjacency can visit just its sources. For many independent, changing flags,
sparse storage avoids the product of flag combinations. Plan lifetimes and
table and page high-water marks matter for workloads with changing schemas.

A `World` has one writer. A batch supplies up to two exclusive table outputs and read access
to other table columns. This uses Blood's borrow checker to keep structural
changes outside the loop. A deferred command records a full handle and checks
it again during playback. The canonical collector scans slots or sorts matches
depending on coverage. No clock readings, randomized scheduling choices or map key
iteration drive simulation order.

## Limits

* IDs are local to a world or replay timeline. They do not authenticate a caller.
* Memory exhaustion remains a host concern. Slot limits control live allocation,
  while schemas, graph size, retained capacity and snapshots also consume memory.
* The component ABI consists of explicit words and tags. There are no native
  object lifecycle hooks or borrowed pointer components.
* Queries implement conjunction, grouped disjunction, exclusions, versions and direct relation terms.
  There is no expression parser, wildcard variable binding or automatic traversal.
* Snapshots are in-memory values for the same program and schema. Portable
  checkpoints carry world data and require schema checks and new query plans.
  Deterministic replay also requires stable external input, arithmetic and system order.
