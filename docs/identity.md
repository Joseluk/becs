# Identity and lifecycle

A handle is local to one `becs.World`. Keep the owning world alongside any external
index. Two worlds can issue identical handles. Give saved or remote objects a separate
application identity if they must outlive a world.

| Call | Contract |
|---|---|
| `becs.World.new() -> becs.World` | Empty. No host capabilities. |
| `becs.World.with_limit(limit: u32) -> becs.World` | At most this many slots, allocated on demand. Zero is valid. |
| `world.spawn() -> Option<becs.Entity>` | A live identity, or `.None` if no slot is available. |
| `world.alive(e) -> bool` | True only for a live slot with the same generation. |
| `world.resolve(index: u32, generation: u32) -> Option<becs.Entity>` | Validate a pair and its liveness in one call. |
| `world.despawn(e) -> bool` | Invalidates a live identity immediately. A repeated or stale request returns false and does nothing. |
| `world.clear()` | Despawn all live entities in descending slot order. Preserve generation history and registrations. |
| `world.len() -> u64`, `world.is_empty() -> bool` | Count live entities only. |
| `world.remaining() -> u64` | Count reusable and as yet unallocated slots within the limit. |
| `e.index() -> u32`, `e.generation() -> u32` | Both start at 1. Keep both. |
| `becs.Entity.from_parts(index: u32, generation: u32) -> Option<becs.Entity>` | Rejects either zero. Check the result with `world.alive` on every use. |

`Entity` supports copy, equality and hashing. Its memory layout is private. Passing
a pair of integers to `from_parts` never creates a slot, reserves memory or revives an entity.
A plausible pair can be forged. Liveness does not confer authority.

An `Option<becs.Entity>` field in a [typed record](records.md) stores both
parts. It can still contain an expired reference. Follow a stored reference
only after checking its owning world. Use [relations](relations.md) for links
that should disappear automatically with either endpoint.

The free list reuses the most recently released slot first. Each reuse advances its
generation by one. Releasing generation `u32.MAX` retires the slot permanently, even
in a bounded world. This trades an exhausted slot for the guarantee that an old handle
cannot become valid again during that world’s lifetime. Allocation limits do not catch
host out-of-memory conditions.

Whole-world clear can retire identities independently of the storage cleanup.
It resets column lengths and graph indexes together while preserving queries,
registration keys and generation history. With detailed incident-pair events
enabled, it performs individual removals to keep exactly the same event order.
Use [memory maintenance](memory.md) to release retained buffers afterwards.

## Consumer example

The [consumer test](../examples/lifecycle/lifecycle_tests.blood) exercises this API
across a package boundary. Place the consumer and `pkg/becs` in the same Blood
workspace and add `Dep { name: "becs" }` to the consumer's `deps`. Blood 0.0.23
rejects local paths outside the workspace. For a standalone check, copy just
`pkg/becs` into an ignored test workspace alongside the consumer.
Keep a full `Entity` as a key. For a lookup by external parts, validate the pair first.

```blood
pub fn resolve(world: becs.World, index: u32, generation: u32) -> Option<becs.Entity> {
    let .Some(e) = becs.Entity.from_parts(index, generation) else { return .None }
    if !world.alive(e) { return .None }
    .Some(e)
}
```
