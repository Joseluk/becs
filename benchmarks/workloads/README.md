# Sparse edits, directed links and fragmented queries

Run the [Blood example](../../examples/workloads) and three independent clients
of Flecs, EnTT and Bevy ECS. Each scene is single-threaded. A [Python model](model.py)
checks every tick's totals and the complete final state for each fresh process.
These workloads measure specific access patterns. They don't measure memory,
scheduling or an entire game.

## Reproduce

From the repository root, use Blood 0.0.23 and the [reference toolchains](../reference/README.md).
On Windows use an x64 Native Tools prompt and add `.exe` to the Blood paths.
Create `target` first on a clean checkout.

```sh
blood check
blood lint
blood test --release
blood build workloads.main --release -o target/becs-workloads
python benchmarks/workloads/run.py sparse 1025 145 --repeat 1 --build --becs target/becs-workloads
python benchmarks/workloads/test_workloads.py
```

Set `BECS_WORKLOADS` to the Blood executable to include it in the Python
program tests. Run `python benchmarks/workloads/test_workloads.py ModelTests`
without compilers or external downloads. Without `--becs` the runner selects
the external clients. To check just Blood offline, run the following command.

```sh
python benchmarks/workloads/run.py relations 1025 145 --repeat 1 --only becs --becs target/becs-workloads
```

Choose the sizes and repeats in advance. These commands create three new
CSV files. Omit `--csv PATH` for standard output. Keep all rounds together
with the commands, commit, OS, CPU, machine load, compiler versions and flags.

```sh
python benchmarks/workloads/run.py sparse 100000 120 --repeat 8 --becs target/becs-workloads --csv target/sparse.csv
python benchmarks/workloads/run.py relations 100000 120 --repeat 8 --becs target/becs-workloads --csv target/relations.csv
python benchmarks/workloads/run.py fragmented 100000 120 --repeat 8 --becs target/becs-workloads --csv target/fragmented.csv
```

The first round runs Flecs, EnTT, Bevy and becs in sequence. Each subsequent
round moves the first program to the end. Use `--only NAME` for one client.
For a paired comparison, build the same client against each revision, keep
both executables and alternate their order with the following command.

```sh
python benchmarks/workloads/run.py relations 100000 120 --repeat 8 --baseline target/before --becs target/after --csv target/paired.csv
```

## Scene definitions

Each client takes exactly `SCENE N T`. Require decimal `1 <= N <= 1000000`
and `1 <= T <= 1000`. The runner also requires `--repeat` from 1 through 100.
Entity index `i` and tick `t` start at zero. Store the handles in spawn order.
All values and reductions fit in unsigned 64-bit words. The largest possible
relationship sum per tick is at most `64 * N * (N + 1) / 2`.

### sparse

Start with N entities. Attach a sparse score of `i + 1` when `i % 16 < 2`
and a sparse stamp of 1 when `i % 9 < 2`. Each tick performs four passes
in ascending index order.

1. Remove scores at `i % 16 == t % 16`.
2. Insert scores of `i + t + 2` at `i % 16 == (t + 2) % 16`.
3. Remove stamps at `i % 9 == t % 9`.
4. Insert stamps of `t + 2` at `i % 9 == (t + 2) % 9`.

Then add `t + 1` to each score with a stamp. Count matches and sum the
updated scores. Both memberships rotate, with one residue in each window
surviving the edit. The final row contains score and stamp, with zero
reserved for absence.

### relations

Create 64 target entities in addition to N sources. Store one-based logical
keys on both. Initially source `i` follows target `(i // 8 + 7 * (i % 8)) % 64`.
Each source can follow at most one target. At tick `t`, retarget all sources
with `i % 8 == t % 8` to `(i // 8 + 7 * t + 1) % 64` in ascending source order.
Delete target `(13 * t + 1) % 64` and spawn its replacement with the same key.
Incoming links must disappear, leaving the sources alive and the new target empty.

Look up each source's target and enumerate the incoming sources of each of
the 64 targets. Read the other endpoint's key in both passes. Each direction
must give the same live edge count and sum of `(i + 1) * (target + 1)`.
Check the deleted handle is dead. At the end, rebuild the reverse mapping,
reject duplicate sources and verify keys and handles. Output one forward
and one reverse target key per source, with zero for no link.

### fragmented

Start each entity with a table score of `i + 1`, then attach zero-size tags
for the set bits of `i % 128` from low to high. Require bit 0 and exclude
bit 1. This selects 32 of 128 signatures once N reaches 128. Each tick adds
`t + 1` to the selected scores and records their count and new sum. There
are no edits after setup. Output each final score and its actual tag mask.

## Checks and timing

Each client writes `scene n ticks setup_ns edit_ns step_ns`, followed by T
lines of `count sum` and N final rows in logical order. All fields are
space-separated. Setup includes creating the world, components, entities,
initial links and reusable query state. Edit and step times sum monotonic
intervals over **all** ticks including the first. Edit includes index
maintenance, deletion and replacement. Fragmented has zero edit time.
Step includes the reductions and, for relations, both traversals. Timing
excludes consistency checks after each pass, final verification, output and
teardown. Short intervals may round to zero. There is no warmup or subtraction.

The model follows individual rows with Python integers. Membership repeats
every 144, 512 or 128 indices respectively, so it sums repeated index
progressions exactly and expands every final row. The runner compares the
entire normalized body byte for byte before writing any CSV. A process
failure, mismatch, missing row or invalid time stops the run. The CSV keeps
the raw timings, round, program, parameters, total `visits` and `checksum`
across ticks (one direction for links) and a SHA-256 of the trace plus
final rows with LF line endings. These are deterministic check values for
100,000 entities and 120 ticks.

| Scene | Visits | Checksum |
|---|---:|---:|
| sparse | 333344 | 16711624729 |
| relations | 11172656 | 18156529647865 |
| fragmented | 3000000 | 157381000000 |

## Storage and builds

[build.py](build.py) loads the checkout's [reference builder](../reference/run.py)
by path with a separate output directory. It uses the same pinned commits,
verified hashes, compiler settings and [Cargo.lock](../reference/Cargo.lock).
The generated Cargo manifest changes just the binary name and path.
`--build` fetches missing inputs and runs one build at a time, with Cargo
`--release --locked -j 1`. Rebuild after changing sources or pins. All
downloads and products stay in this directory's ignored `target/`. See the
[dependency licenses and revisions](../reference/README.md#differences-and-sources)
and [notices](../../THIRD-PARTY-NOTICES.md).

* [Flecs 4.2.0](workloads.c) uses `EcsSparse` for both sparse fields,
  `ecs_field_at` for updates, exclusive pairs with remove-on-target-delete,
  and `ecs_each_pair` for reverse lookup. Pair targets affect table layout.
  This build enables `FLECS_QUERY_PLANS` for sparse and negative terms.
* [EnTT 3.15.0](workloads.cpp) uses registry views over sparse sets.
  Its application-maintained index stores a target and slot per source
  and a vector per target. Retargeting swaps the last source into the
  vacated slot and repairs its back pointer. Cleanup explicitly removes
  every incoming link. All index work is included in setup or edits.
* [Bevy ECS 0.18.1](workloads.rs) uses `SparseSet` storage, reusable filtered
  queries and derived relationships backed by `EntityHashSet`. Hooks update
  the reverse collection without cascading despawns.
* [becs](../../examples/workloads/scenes.blood) drives `update_sparse` from
  the score pool, uses `target` and `each_source` on an exclusive relation,
  and updates filtered table batches of up to 1024 words.

The clients share the logical work. Their table migrations, change tracking,
index structures, allocation policies and iteration orders differ. In
particular, the reverse traversal checks membership and values. It
does not require stable neighbor order. becs tests that separately with
a [seeded order model](../../pkg/becs/relation/sources_tests.blood). The
[density probe](../../examples/probes/README.md#density-and-allocation-costs)
measures several levels of sparsity and fan-in with a fixed entity count.
