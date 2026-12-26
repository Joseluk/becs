# Bounded removal history

A [changed query](queries.md) can return current records. Removal history
covers records and entities that have disappeared. It is off by default.
Use it for incremental projections into an external index, for example.

1. Enable it **once** with `world.track_removals(capacity)`. A positive
   capacity starts a fresh stream and returns its initial `RemovalCursor`.
   Storage grows on demand. Zero disables the stream and releases the buffer.
   Changing the capacity invalidates all previous cursors.
2. Build the external state from the current world and keep its
   `world.version()` as the component cursor. Other readers can subscribe
   independently with `world.removal_cursor()`.
3. After a step, call `world.read_removals(cursor) { event => ... }`. The
   return value is the next optional cursor. Read the stored changes first,
   then apply the current values from `Filter.changed(key, previous_version)`.
   This order handles re-adding a component in the same interval. Advance
   both cursors only after successful projection.
4. If the read returns `.None`, rebuild the projection from current data
   and obtain fresh cursors. The reader receives **no partial suffix** when
   a reset, overrun or out-of-range position prevents a complete read.
   A successful empty read returns the same cursor.

See the [consumer test](../examples/lifecycle/projection_tests.blood). Always
use the full entity as a key, including its generation. The stream records
successful operations in commit order, including deferred edits during flush.

| Event | Meaning |
|---|---|
| `.Component { entity, key }` | An explicit component or tag removal succeeded. |
| `.Pair { source, relation, target }` | An explicit unlink or exclusive retarget removed this exact pair. |
| `.Despawn(entity)` | Drop the entity, all its components and all incident links. One event covers the entire cleanup. |

Invalid requests, repeated unlinks and unchanged links generate no records.
For a projection depending on the remaining endpoints of a deleted entity,
enable `world.track_removals_with(capacity, .IncidentPairs)` instead of the
default `.Coalesced` mode. It emits each outgoing pair, then each remaining
incoming pair, then the despawn, preserving insertion order within each
direction. A self-link appears once. Each event consumes one history entry.
Use `world.matches(query, source)` to recheck surviving sources. For example,
deleting a target can cause a source to enter an `unrelated` query even
when none of the source's components were written.

An insertion or a new target does not generate a removal. Track positive
relation edits at the call site or read the current adjacency after a change.
A projection whose membership depends on other keys must also handle changes
to those keys. The component version and the removal cursor are separate.

A reader never consumes another reader's events. Cursors belong to their
world and timeline. In-memory snapshots preserve the stream. Portable
checkpoints omit it, so restart tracking after loading and rebuild external
state. Sequence exhaustion disables tracking permanently in that timeline
instead of wrapping an old cursor into a new stream. Capacity bounds the
number of retained events. Vector capacity can include allocation slack.
