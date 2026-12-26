# Typed records

A `becs.Record` gives a Blood value a fixed width in 64-bit words. Derive it
on a struct and register as many independent keys for that type as you need.
The [runnable example](../examples/records/main.blood) uses a table for
transforms and a sparse pool for occasional motion.

```blood
@derive(Copy, becs.Record)
priv struct Transform {
    x: i64
    y: i64
    scale: f32
}

@derive(Copy, becs.Record)
priv struct Motion {
    dx: i32
    dy: i32
}
```

```blood
let world = becs.World.new()
let poses = world.record<Transform>(.Table)
let motions = world.record<Motion>(.Sparse)
let visible = world.query(becs.Filter.new().with(poses.component()))
let .Some(e) = world.spawn() else { return }
assert poses.set(mut world, e, Transform { x: -8, y: 3, scale: 1.5 })
assert motions.set(mut world, e, Motion { dx: 4, dy: -7 })
let count = poses.update(mut world, visible, 64) { batch, row, mut pose =>
    if batch.record(row, motions) is .Some(motion) {
        pose.x += motion.dx.to_i64()
        pose.y += motion.dy.to_i64()
    }
    pose.scale *= 2.0
}
assert count == 1
```

Each matching transform doubles in scale. Only entities with motion move.
Leave an optional key out of the filter. `batch.record(row, key)` returns
`.None` for an absent table or sparse component, an out-of-range row or the
exclusive output. The callback edits a decoded value. The key writes it back
when the callback returns.

## Keys and batches

* `key.get(world, e)` returns an optional value independent of the world.
  `key.set(mut world, e, value)` inserts or overwrites. Use
  `key.remove(mut world, e)` to remove once. Stale handles give `.None`
  or `false`.
* `key.component()` is the [ordinary component](storage.md) for filters,
  prepared layouts and raw access. `world.bind_record<T>(component)` makes
  a typed key for an existing registration, returning `.None` for an unknown
  component or a width mismatch. The caller chooses the schema. Equal widths
  cannot establish field meanings. Keep all keys with their own world.
  `world.record_at<T>(index)` combines registration lookup with the same width
  check when rebinding a [portable checkpoint](checkpoints.md).
* `key.update(mut world, query, size) { batch, row, mut value => ... }`
  edits matching table values. Use
  `key.update_sparse(mut world, query, size) { entity, mut value => ... }`
  for matching members in packed sparse order. Each returns the number of
  values written. As with [raw updates](queries.md), all rows lent count as
  changed even if the value stays equal. Wrong storage, zero size, tags
  and released queries visit no rows.
* `a.update_with(mut world, query, b, size) { batch, row, mut left, mut right => ... }`
  edits two dense records in one traversal. The keys must be distinct.
  Both writes share one version. See the [consumer test](../examples/records/coordinated_tests.blood)
  for an example with two mutable records and an optional sparse input.
* When working directly with a flat column, use `key.read(words, row)` and
  `key.write(mut words, row, value)`. A partial final row invalidates the
  whole slice. Out-of-range rows give `.None` or `false`. A bare slice has
  no component identity, so pass the matching key. Zero-width records are
  tags. An empty slice alone cannot count them, but `get` and `batch.record`
  distinguish presence from absence.

Each `RecordKey<T>` allocates a reusable one-record buffer on its first
valid `set`. Registration, read-only binding and batch updates do not need
that buffer. Pass the key by read borrow for queries and by
`mut` when a helper needs to call `set`. Structural edits may grow world storage.
The [budget tests](../pkg/becs/record/batch_tests.blood) exercise cached
updates and optional reads with `@budget(max_heap_allocs: 0)`.

## Encoding

Blood 0.0.23 expands `@derive(becs.Record)` into a width and two checked
methods. Use it on simple structs with owned fields. It uses one
[`becs.Word`](storage.md#typed-access) per field in declaration order. Native
padding and alignment play no part. An empty struct takes zero words.
Define `Word` on your own field types to pack several small values together.

| Field | Encoding and decoding |
|---|---|
| Signed and unsigned integers | Sign-extend or zero-extend on write. Read the low bits at the field width. |
| `f16`, `f32`, `f64` | Store the exact bits in the low part of a word. Read them with `from_bits`, including infinities, signed zero and NaN payloads. |
| `bool` | Store 0 or 1. Read any nonzero word as true. |
| `Option<becs.Entity>` | The index occupies the low 32 bits and the generation occupies the high 32. Write zero for absence. Either part zero decodes as absent. Check liveness separately. |

A read followed by a write can canonicalize unused high bits or a nonzero
boolean. Use a `u64` for a field that must retain every input bit.
Refinements need an explicit policy for out-of-domain values. A field
declared as a type parameter can also need a manual implementation.
Blood 0.0.23 adds a `Record` bound to that parameter during derivation
even when the field only needs `Word`.

To supply a different layout, implement `becs.Record` directly. Keep
`word_count() -> u16` constant. `encode(value, mut words)` must fill exactly
that many words and return true, or return false without writing for any
other length. `decode(words)` must return `.Some(value)` for **every** bit
pattern at the right width and `.None` otherwise. Its `from {}` contract
prevents a decoded value from borrowing the input. Keep custom conversions
allocation-free on hot paths. See the [maximum-width codec](../pkg/becs/record/batch_tests.blood)
and [raw bit tests](../pkg/becs/record/record_tests.blood).

```sh
blood run records.main --release
blood show --expanded records.Transform
blood test --release -k "record"
```
