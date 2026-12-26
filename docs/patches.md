# Applying several component edits together

A prepared patch writes or replaces a list of components and removes another
list in one operation. Unlike a [deferred command buffer](replay.md), every
precondition is checked **before** changing the world. The destination table
is built directly, skipping intermediate archetypes. Use a [spawn layout](storage.md#prepared-spawns)
instead for newly created entities.

```blood
let .Some(promote) = world.patch([level, active, bonus], [waiting]) else { return }
let ok = promote.apply(mut world, entity, [7, 45])
```

Here `level` and `bonus` are one-word keys and `active` and `waiting` are tags.
The write order defines the record layout. Mix table and sparse components
freely. Keys must be known, distinct and absent from the other list. Use
`patch.width()` to get the required word count.

* `apply(mut world, e, words)` rejects a stale entity, a missing required
  removal or a record of the wrong length. Supplying an existing key is an
  explicit write, including a zero-width tag. Other components keep their
  values and change versions. Relationships and prefab status are unchanged.
* `apply_many(mut world, ids, words)` accepts consecutive records in entity
  order. All handles must be live and distinct. Zero-width patches take
  an empty word slice and use `ids.len()` as the count. A single failure
  rejects the entire request, with no row changes, new tables, history entries
  or cursor movement. Validation uses a temporary set of live slot numbers.
* A batch of writes shares one version. A removal-only patch leaves the
  component cursor unchanged. [Removal events](removals.md) follow the input
  entity order and the removal list within each entity.
* Reuse the patch. It prepares a transfer for each source table on first
  encounter. `patch.clear_cache()` releases those transfers without changing
  the edit. The cache belongs to the caller. Rebuild patches when adopting
  a new world or checkpoint.

[Tests](../pkg/becs/storage/patch_tests.blood) cover 130 simultaneous writes
with one table transition, rejection without partial edits, warm updates
without heap allocation, mixed layouts, and template instantiation.
