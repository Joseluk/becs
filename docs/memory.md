# Storage inspection and reclamation

World storage normally keeps a high-water capacity to reuse on later frames.
Choose a maintenance point explicitly, for example after unloading a part of a
simulation. Both operations require exclusive access to the world.

| Call | Effect |
|---|---|
| `world.stats()` | Count live and issued slots, registrations, occupied and empty table storage, sparse pages, edge slots and plans. Time depends on tables, columns and pools. |
| `world.trim_empty()` | Release empty table column descriptors, empty row and value buffers, unused sparse pages and vacant pools' storage. A fully empty graph can release all its edge storage. |
| `world.compact()` | Also fit allocated dense and sparse arrays to their current lengths, drop transition caches, and repack the graph while preserving both adjacency orders. |
| `world.prune_empty()` | Explicitly discard unused non-root signatures. Rebuild cached table masks and invalidate prepared layouts if anything was removed. |

Slot generations and free-list order survive all three operations. During
`trim_empty` and `compact`, prepared layouts,
queries, component and relation keys, change cursors and packed ordering remain
valid. Empty table IDs and signatures stay in the world so a future refill uses
the same position in a query. Reusing an emptied layout reconstructs its
columns. The first use of a discarded transition rebuilds its cache entry.

`stats().linked_records` counts out-of-line sparse memberships. The first
three pool numbers normally fit in the slot. Larger sets use an ordered link
per member. Compaction moves small sets back into their slot when possible.
This only changes the index representation. Packed order and checkpoint
bytes stay the same.

`stats().source_blocks` counts active [reverse adjacency blocks](relations.md#reading-busy-targets).
`source_block_slots` includes blocks on the free list. Each slot has 64
eight-byte entity handles, 64 eight-byte edge IDs and a small header. The
counts exclude spare vector capacity. A target with only a few incoming
edges needs no block. A busy target may retain gaps to preserve insertion
order. Empty blocks are reusable across targets. Bulk clearing a world
with live edges resets both counts while retaining buffers for refill. With incident-pair logging
enabled, clear detaches each edge and retains the free list. Call
`trim_empty()` to release the buffers of an empty graph or `compact()` to
rebuild a live graph.

Compaction is synchronous and may temporarily hold old and new storage. Graph
compaction uses the same canonical edge order as portable checkpoints. The
time depends on the historical high-water mark of the direct adjacency index
as well as the live edges. Scratch space depends on live edges. Prefer
`trim_empty` when you only
want to release empty tables. Schema cardinality and slot history still matter.
Unbounded registration of unique schemas can consume unbounded memory.

## Reclaiming signatures

`stats().signature_keys` counts all keys in all dense signatures, including
those with no live rows. It is the value charged to the checkpoint's
`max_columns` budget. The separate `table_columns` count describes allocated
column descriptors. Those are created lazily, including on checkpoint load.
For instance, adding 181 distinct table tags one at a time leaves 16471
signature keys across a chain of intermediate tables. The default checkpoint
budget is 16384. Use a [patch](patches.md) or prepared spawn to avoid that
chain, and `world.checkpoint_size(limits)` to check a save before producing it.

When unused signatures themselves become expensive, flush pending commands,
call `let removed = world.prune_empty()` at a deterministic maintenance
point, then call `layout.refresh(mut world)` on layouts you still need.
If any table was removed, every old layout rejects spawns until refreshed,
including layouts stored in deferred commands. Reusable patches validate
their cached routes on use. Registration keys, cached queries, existing
entity order, change stamps, removals and explicit links remain intact.
Newly recreated signatures join at the end of creation order. Replay the
same maintenance operations if future batch order matters. A call with no
empty non-root tables is a no-op, as is a call after the layout epoch
has reached `u64.MAX`. The [regression tests](../pkg/becs/storage/prune_tests.blood)
exercise checkpoint recovery, order and invalidation.

## Reproduce the census

```sh
blood run probes.memory.main --release
```

The [probe](../examples/probes/memory.blood) creates 131072 entities and
one target across 64 prepared layouts, with eight words per dense record
and two more words on a subset of entities. It removes 15 of every 16
entities, trims and compacts, then repopulates using the original layouts.
It checks surviving records, query results, stale handles and target links.

| Stage | Live entities | Payload words | Reserved words | Table columns | Edge slots |
|---|---:|---:|---:|---:|---:|
| Full | 131073 | 1223338 | 1310720 | 128 | 131072 |
| After removal | 8193 | 76458 | 1310720 | 128 | 131072 |
| After trim | 8193 | 76458 | 327680 | 8 | 131072 |
| After compact | 8193 | 76458 | 76458 | 8 | 8192 |
| Refilled | 131073 | 1223338 | 1310720 | 128 | 131072 |

These are container counts observed with Blood 0.0.23 on Windows x86-64.
Each payload word is eight bytes. `word_capacity` covers the component value
arrays only. Row headers, version stamps, maps, index pages, the allocator,
the executable and any retained snapshots contribute separately to process
memory. The probe makes no claim about memory returned to the operating system.
