# Deferred edits and replay

Use fixed simulation steps. Feed the world the same registrations, initial data,
ordered edits and external inputs. Call systems in [schedule order](schedule.md).
Normal [batch order](queries.md) depends on the history of the world. Take
`world.ordered(query)` when the required order is ascending identity index.

## Deferring structural edits

A query borrows storage. Collect edits instead of changing that storage while the
callback runs.

```blood
let commands = becs.Commands.new()
world.each(expired, 256) { batch =>
    for e in batch.entities() { commands.despawn(e) }
}
let report = world.flush(mut commands)
```

The buffer records `spawn`, `spawn_in`, `spawn_batch`, `instantiate`, `despawn`, `set`, `set_words`, `add`,
`remove`, `link` and `unlink`. `set_words` copies a correctly sized record at
enqueue time into a shared word buffer. A width mismatch records a rejection
without copying the payload. Pass a [prepared layout](storage.md#prepared-spawns)
and complete records to either prepared spawn. Layouts are retained once per
distinct shape and field order in the buffer. A batch is one command, with
capacity checked at its position in the stream. It either appends all its
handles in order or appends none. See the [deferred spawn tests](../pkg/becs/command_batch_tests.blood).
Flush validates every operation in FIFO order against the current world, then
empties the buffer for reuse. A failed operation leaves previous effects in place
and does not stop following operations. Read `report.applied` for the success
count, `report.rejected` for zero-based failed command positions and
`report.spawned` for successful creations in order. Resolve these IDs in a
later phase if they need new components or links. A stale ID cannot modify a
replacement even if both operations occur in the same flush.

## Checkpoints

`let checkpoint = world.snapshot()` takes an owned deep copy. Use
`let branch = checkpoint.restore()` to start an independent world, or
`let branch = checkpoint.into_world()` to consume the checkpoint without
another copy. Recording and restoring copy live contents, slot state and cached
query plans. Budget for an extra world per retained checkpoint. For a stable
binary representation, use the [portable codec](checkpoints.md) and recreate
your query plans and [removal history](removals.md) on load. External resources, schedules, input
queues and commands belong to the caller. Clone a command buffer before
flushing it to replay a frame.

A restored world is a **separate timeline**. Handles that were live when the
checkpoint was taken refer to the restored state. Discard external references
and work from the abandoned future. The replay deliberately gives the same
IDs to subsequent identical spawns. No generation check can identify the
originating timeline of two equal handles. Keep a separate timeline or session
identifier in external caches, and reset change cursors to their checkpoint
values.

See the [checkpoint test](../pkg/becs/snapshot_tests.blood) for independent
timelines, free-list order and replay of the same operations. The
[command tests](../pkg/becs/commands_tests.blood) include deferred component
moves and stale edits after slot reuse.
