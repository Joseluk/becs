# Component storage

A component belongs to the world that registered it. Each registration returns a
distinct key, even for the same layout. There is no global registry, fixed bit mask
or reserved component numbering scheme. Reuse keys for the lifetime of the world.

```blood
let w = becs.World.new()
let score = w.register(.Table)
let asleep = w.register_words(.Sparse, 0)
let bounds = w.register_words(.Table, 3)
let .Some(e) = w.spawn() else { return }
let dimensions: [u64; 3] = [3, 5, 8]
assert w.set(e, score, 10)
assert w.set_words(e, bounds, dimensions)
assert w.add(e, asleep)
assert w.get(e, score) == .Some(10)
assert w.has(e, asleep)
assert w.remove(e, asleep)
```

| Operation | Semantics |
|---|---|
| `register(storage)` | One 64-bit word per entity. |
| `register_words(storage, width: u16)` | A fixed number of words. Width zero is a tag. |
| `set(e, key, value)`, `set_words(e, key, words)` | Insert or overwrite. A mismatched width fails without changing the world. |
| `add(e, tag)` | Attach a zero-width tag. Repeating the operation succeeds without another write. |
| `get(e, key)` | Optional scalar. A missing component and a non-scalar both give `.None`. |
| `get_words(e, key)` | Optional borrowed record. A present tag has an empty record. |
| `edit(e, key) { mut words => ... }` | Edit one present table or sparse record in place. Tags, missing values and stale entities return false without advancing the cursor. |
| `has(e, key)`, `remove(e, key)` | Test membership or remove once. Both reject stale entities. |
| `version()`, `change_of(e, key)` | Read a change cursor or the optional added and last-written versions. |

Take a version before the writes you want to observe. Setting even the same value
counts as a write. Unrelated migrations and swap removal preserve both timestamps.
Removing a component discards its history. Re-adding it starts a new lifetime.
Versions count component writes, independently of frames and wall time.

## Typed access

For several fields, use [derived records](records.md). They support both
storage kinds, optional reads and one or two typed outputs in a single pass.

Use `world.key<T>(storage)` for a type that implements `becs.Word`. The two
conversion functions are explicit, so the component's representation can be independent
of native padding and byte order. A value with two signed coordinates, for example,
can put the bit patterns of x and y in the low and high halves of a word. See the
[round-trip test](../pkg/becs/storage/key_tests.blood). Call `key.set(mut world, e, value)`,
`key.get(world, e)` and `key.remove(mut world, e)`. The raw key is `key.component()`.

Use fixed-width records for larger values. The library stores words, without
interpreting pointers or managing resources referenced by the words. Keep strings,
assets and other variable-sized owners in a separate store and use application keys.
Choose encodings that accept the full range of values your raw writers can produce.

## Prepared spawns

Use `let .Some(layout) = world.layout([velocity, position]) else { return }`
to prepare a repeated combination of distinct table keys. The layout interns
only the final archetype. Values follow the order of the supplied keys, even
when the table uses another order. Tags consume no words.

* `spawn_in(layout, words)` returns one optional entity and accepts a tag-only
  layout with an empty input.
* `spawn_batch(layout, words)` accepts consecutive records of the same width.
  It rejects zero-width layouts, partial records and batches that cannot fit
  in `world.remaining()`. Validation happens before any slot is allocated.
  The result owns the new handles in input order. Use
  `spawn_batch_into(layout, words, mut ids)` to append to a reusable buffer.
  A batch has one insertion version.

See the [layout tests](../pkg/becs/storage/layout_tests.blood). The
[movement scene](../examples/movement/scene.blood) uses one prepared layout
for stationary entities and another for moving ones.
Use [patches](patches.md) to apply several assignments and removals to
existing entities with a single table transfer per entity.

## Choosing storage

* **Table** groups entities by their sorted set of table keys. Every column is
  contiguous. Adding or removing a table key moves one row, preserving values and
  timestamps for the other keys. The first transition interns a signature and caches
  both directions. Existing combinations reuse their tables. Overwriting a value
  stays in place. Like [Flecs](https://www.flecs.dev/flecs/Queries.html), the
  design makes matching a whole table possible.
* **Sparse** leaves table membership unchanged. A paged index maps slot numbers
  to packed records. Each record also holds the complete entity. The design follows
  the [sparse sets in EnTT](https://github.com/skypjack/entt/wiki/Entity-Component-System).
  Low page numbers use direct headers that grow in proportion to page occupancy.
  Isolated high indices use a map. Only occupied pages need entry buffers.
  Up to three small pool numbers fit directly in the slot. Entities with
  longer lists or larger numbers use links only for their own memberships.
  Either way, despawning visits just the entity's pools. Sparse membership is a per-row test in a
  table query. [Sparse batches](queries.md#starting-from-sparse-members)
  let a rare component drive the scan instead.

Choose tables for repeated scans and sparse storage for independent flags or rare
values. Every distinct table signature encountered is retained for reuse. Many
independent flags can create exponentially many combinations, even if few entities
are alive at once. Each sparse pool retains its packed capacity and at most
one empty index page for reuse. Use [storage inspection and compaction](memory.md)
to measure and reclaim slack without invalidating layouts.
Removing a row moves the last row into its place. Keep handles across edits and
borrow slices only for the current operation.

## Verification

Run `blood test --release --seeds 64 -k "mixed storage"` to check a sequence of
writes, removals, despawns and immediate slot reuse against a rectangular array
of optional values. The model also checks table locations and sparse back pointers.
[Other cases](../pkg/becs/storage/storage_tests.blood) cover page boundaries,
zero-length and multi-word values, and more than 128 keys on one entity.
