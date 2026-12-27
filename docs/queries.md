# Cached queries

```blood
let moving = w.query(becs.Filter.new().with(position).with(velocity).without(asleep))
let count = w.update(moving, position, 256) { batch, mut out =>
    if batch.column(velocity) is .Some(speed) {
        for i in 0..out.len() { out[i] += speed[i] }
    }
}
```

This example uses one unsigned word per position and velocity. Choose the
arithmetic and encoding for your own data. Keep queries with their world. A query
stores matching table IDs in groups of 64 bits, updated as new archetypes appear.
Iteration intersects these groups with a world-wide occupancy mask, skipping
empty tables in creation order. Refilling an empty table updates one bit,
independently of the number of queries. A query does not retain rows or pointers
to data. Call `w.release_query(q)` when a plan is no longer needed. Releasing it
also invalidates any cloned handles.

## Terms

Chain `with(c)`, `without(c)`, `added(c, since)` and `changed(c, since)` on
`becs.Filter.new()`. Every term must hold. An empty filter matches all ordinary
entities. Table membership is checked when the table meets the query. Sparse
membership and change versions are checked on each matching row. Use an
optional column directly in the callback by leaving it out of the filter.
Use [relation terms](relations.md) to require an exact target or any target.
These also operate on individual rows and can split a table into shorter runs.

Use `any_of([a, b])` to require at least one of two components. A second
group adds another requirement. For example, `Filter.new().any_of([a, b]).any_of([c, d])`
requires one member of each group. A group can mix storage kinds. Matching
two alternatives still yields one entity. Empty groups match nothing.
Groups with only table keys are resolved once per archetype. Mixed groups
also cache the tables satisfying a dense alternative. When all row terms
are resolved that way, the query can write the whole column with one stamp.

Capture `let cursor = w.version()` before writing. The added filter checks
insertion after that cursor. Changed also checks overwrites, even if the bits
were equal. Removing and re-adding counts as an insertion. Removed values
cannot match. Use the optional [removal history](removals.md) to track
disappearances. A change query keeps its cursor between calls. Use
`w.since(q, new_cursor)` to advance all its version terms. At `u64.MAX`
the counter saturates and values stamped at that version keep matching.
This avoids losing writes at exhaustion.

The world keeps conservative upper bounds for both versions per column.
Above 256 rows it also tracks one pair of bounds per 256-row block. Queries
skip blocks where a mandatory version condition cannot hold, then check
individual records. Removal can leave a bound higher than the true maximum.
This only costs an extra check. Moving a row into a block raises that block's
bound before the next query. Full-column writes still take one stamp.

## Batches

* `w.count(q)` counts matches. With only table terms it sums table lengths.
  For a required sparse key or an exact relation target it can start from
  the smaller mandatory set instead. The choice uses current sizes on each
  call, including after relinking and slot reuse.
* `w.first(q)` returns the first matching entity in batch order or `.None`.
  It stops at the first match. Structural edits can change which entity comes first.
* `w.matches(q, e)` checks a single handle against exactly the same predicate
  without scanning. A stale entity or a released query gives false.
* `w.each(q, size) { b => ... }` reads nonempty, contiguous runs of up to
  `size` matching entities. Size zero or a released query visits no rows.
* `b.len()` counts rows. `b.entities()` gives handles in column order.
  `b.column(c)` borrows a flat slice of `b.len() * c.width()` words for
  a present table key. A tag has a present, empty slice. Missing and sparse
  keys give `.None`. Use `b.words(row, c)` for one record, including sparse data.
* `w.update(q, output, size) { b, mut words => ... }` lends the table output
  exclusively. The output is unavailable through the read accessors. Use
  a nonzero-width table key. Only rows with that output are visited, and all
  visited rows are marked written at one version. Both batch operations return
  the number of visited entities. Do structural work after the callback.
  A full-column write records one version for the column. Each row carries an
  arrival version so a later migration cannot inherit a write that preceded it.
  Partial writes stamp only matching rows. The [allocation test](../pkg/becs/query/change_tests.blood)
  checks the dense update path with a zero-allocation budget.
* `w.update_two(q, first, second, size) { batch, mut left, mut right => ... }`
  lends two distinct, nonempty table columns. A missing output skips the table.
  Aliased outputs, tags and sparse outputs visit nothing. The read accessors
  hide both outputs. Their flat slices respect the individual record widths
  and share a single write version. See [two-output tests](../pkg/becs/query/two_tests.blood).
* `w.ordered(q)` returns a vector in ascending entity index order, independent
  of table history. `w.ordered_into(q, mut ids)` clears and reuses an existing
  vector. For dense table-only queries covering at least a quarter of issued
  slots, becs visits slots directly in order. Other plans collect candidates
  and sort only the matches. This optimization does not change batch order.

## Starting from sparse members

When few entities have a particular sparse key, start from that pool.
This tests only its members against the cached tables and remaining row
terms. Pass the same query to either operation. The key is an additional
requirement, even if it is absent from the query.

```blood
let n = w.update_sparse(q, counter, 64) { ids, mut values =>
    for i in 0..ids.len() { values[i] += 1 }
}
```

`each_sparse(q, key, size)` lends entity and word slices in packed pool order.
`update_sparse` lends the words exclusively. Both group contiguous matches
and return the number of entities visited. If all live tables qualify and
the only row term is a sparse inclusion or exclusion, the packed driver
tests membership directly. A second pool containing every live entity or
none at all resolves this test once for the entire pass. This decision is
repeated on each invocation, including after a template appears or a table
empties. Records still have `key.width()` words each. A sparse tag works on
reads with an empty word slice. Dense
keys, zero size and tag writes visit nothing. The [sparse batch tests](../pkg/becs/query/sparse_tests.blood)
exercise compaction, change cursors, pairs and the allocation budget.

The batch size is an upper bound. A single isolated match produces a
one-row callback. The scan can skip a row it already found to be missing
at the end of a run. At the requested batch limit, it resumes on the
first untested row. The [span tests](../pkg/becs/query/sparse_span_tests.blood)
verify these boundaries for reads and writes, including singleton changes
on opposite sides of a version block.

## Order

Normal iteration follows table creation order and then packed row order.
Removing or moving a row can replace it with the last row. The same ordered
operations and inputs give the same batches. No hash map traversal determines
the result. Sparse terms can split runs into small batches. Explicit sparse
iteration follows the selected pool instead, so its order can differ from
table order. Use the same traversal policy when replaying a simulation.

These [tests](../pkg/becs/query/query_tests.blood) exercise cache updates,
change filters, multi-word columns, partial batches and a [schedule](schedule.md)
using real component keys.
