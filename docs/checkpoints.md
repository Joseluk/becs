# Portable checkpoints

A checkpoint is an owned byte vector for one world. Save it at a simulation
boundary. The application supplies a stable schema number and handles storage
or transport. Decoding constructs a fresh world and returns it only after
validation. A rejected input leaves the running world untouched.

```blood
namespace demo

test "resume the one-score schema" {
    let schema = 42u64
    let limits = becs.CheckpointLimits { max_bytes: 4096, max_slots: 32 }
    let world = becs.World.with_limit(32)
    let score = world.register(.Table)
    let .Some(e) = world.spawn() else {
        assert false
        return
    }
    assert world.set(e, score, 9)
    let bytes = world.checkpoint(schema, limits)?
    let loaded = becs.World.from_checkpoint(bytes, schema, limits)?
    let .Some(key) = loaded.component_at(0) else {
        assert false
        return
    }
    assert key.storage() == .Table && key.width() == 1
    assert loaded.component_at(1).is_none() && loaded.relation_at(0).is_none()
    let scored = loaded.query(becs.Filter.new().with(key))
    assert loaded.first(scored) == .Some(e) && loaded.get(e, key) == .Some(9)
}
```

## Application contract

| Call | Result |
|---|---|
| `world.checkpoint(schema: u64, limits: CheckpointLimits)` | `Vec<u8>` or a typed `CheckpointError` failure |
| `world.checkpoint_size(limits)` | Exact encoded bytes or a limit error without writing a buffer |
| `world.checkpoint_into(schema, limits, mut bytes)` | Reuse an existing `Vec<u8>`. Budget failures leave the destination intact. |
| `World.from_checkpoint(bytes: [u8], schema: u64, limits: CheckpointLimits)` | An independent `World` or a typed `CheckpointError` failure |
| `world.component_at(index: u64)` | `Option<Component>` by zero-based component registration order |
| `world.key_at<T: Word>(index: u64)` | `Option<Key<T>>` for a one-word component at that same index |
| `world.record_at<T: Record>(index: u64)` | `Option<RecordKey<T>>` if a registered component has the required width |
| `world.relation_at(index: u64)` | `Option<Relation>` by zero-based relation registration order |

Choose a schema ID for an exact sequence of component layouts, relation kinds
and application word encodings. Change it when any of those meanings change.
All 64 bits are application-defined. Pass the expected ID from your program.
An input can claim any ID. Before adopting a loaded world, verify each storage
kind, width and relation kind, check that the next indices are absent, and
validate application values and external references. The codec cannot infer
the type of a word or establish who supplied it. Use a separate integrity or
authentication mechanism where required. Keep pointers and host resources
out of component words.

The [consumer](../examples/checkpoint/smoke.blood) rebinds a typed key, a
sparse value, a tag and two relations. Calling registration methods again
would create additional keys. Rebuild layouts and queries with the rebound
keys. A decoded world starts with no query plans. Discard old query handles
even if a new plan later uses the same slot. The [in-memory snapshot](replay.md)
still retains query plans.

Treat the result as a new timeline. Handles that were live at save time
resolve there. Discard references from the abandoned future, which can later
compare equal to new handles. Keep authoritative application IDs and timeline
IDs outside the world. Restore external assets, schedules, change cursors,
command queues and inputs separately. Identical subsequent operations visit the same
rows and neighbors and allocate the same entity generations in the same order.

## Bounds and failures

Use `CheckpointLimits {}` for the defaults. Both directions apply the lower
of each supplied value and its portable ceiling. All fields are inclusive
aggregate counts. Zero disallows the corresponding resource.

| Field | Default | Ceiling | Counts |
|---|---:|---:|---|
| `max_bytes` | 16,777,216 | 67,108,864 | Complete wire image |
| `max_slots` | 131,072 | 1,048,576 | Allocated slots, including free and retired |
| `max_components` | 4,096 | 32,768 | Registered table and sparse components |
| `max_relations` | 1,024 | 32,768 | Registered relations |
| `max_tables` | 2,048 | 8,192 | Tables, including empty ones |
| `max_columns` | 16,384 | 131,072 | Sum of all table signature lengths |
| `max_records` | 524,288 | 2,097,152 | Dense cells and sparse members, including tags and prefab markers |
| `max_words` | 1,048,576 | 8,388,608 | Payload words across all records |
| `max_sparse_pages` | 4,096 | 32,768 | Occupied 256-slot pages, counted separately per pool |
| `max_pairs` | 8,192 | 1,048,576 | Live directed edges |

The world's own slot limit can be any `u32`, including zero. It governs future
spawns. Decoding allocates only for slots actually present. Keep the input
bounded while reading it into memory. The byte limit covers the wire image.
The live world, indexes, spare vector capacity, graph traversal buffers and
the input itself also need memory. Set limits appropriate to the host. A host
allocator failure remains outside the typed failure contract.

The encoder checks the exact size before allocating its output. Graph ordering
may need scratch storage even when the output buffer is reused. The decoder
checks the header and minimum section sizes before constructing the world.
It charges extra signatures, rows, record widths and sparse pages as they
appear, checking counts by division before multiplying. It builds indexes
using the ordinary world maps. Graph validation walks paths iteratively and
finishes each tree edge once. Keep the pair and table caps conservative for
untrusted data as map lookup cost also depends on hash distribution. See
[storage reclamation](memory.md#reclaiming-signatures) if a world exceeds
its table or signature budget even after despawning many entities.

| `CheckpointError` | Meaning |
|---|---|
| `.BadMagic` | The first four bytes are different |
| `.UnsupportedVersion` | The format version is unknown |
| `.WrongSchema` | The application ID differs from the expected ID |
| `.Limit` | A resource budget or portable ceiling was exceeded |
| `.Truncated` | A field or declared section has insufficient bytes |
| `.Malformed` | Invalid key, count, reference, membership, ordering, stamp or graph |
| `.Trailing` | Extra bytes follow a complete world |

A failure reports the first check that rejects the image. Structural validation
does not establish that a particular gameplay history produced a valid world.

## Format version 1

All integers are unsigned and little-endian. Fields are consecutive, without
alignment, padding or native structures. Counts, indices and codes are `u32`.
Schema, cursor, change stamps and component words are `u64`. A slot reference
is a **one-based** index into the single generation array. Every reference to
a live slot therefore uses its full saved identity. Component and relation IDs
use separate **zero-based** spaces.

The fixed header occupies 52 bytes.

| Offset | Bytes | Value |
|---:|---:|---|
| 0 | 4 | ASCII `BECS` (`42 45 43 53` in hex) |
| 4 | 4 | Format version `1` |
| 8 | 8 | Application schema ID |
| 16 | 8 | World change cursor |
| 24 | 4 | World slot limit |
| 28 | 4 | Component count |
| 32 | 4 | Relation count |
| 36 | 4 | Allocated slot count |
| 40 | 4 | Table count |
| 44 | 4 | Free count |
| 48 | 4 | Pair count |

A **record** consists of the added stamp, the effective last-written stamp
and exactly the registered number of words. Ordinary records require
`1 <= added <= written <= cursor`. Tags have both stamps and no words.
The private prefab marker has equal stamps and also permits zero. Dense
records use the result of `table_change`, resolving any whole-column write.
Loading sets row arrival to the saved cursor. Only later whole-column writes
can affect the restored records.

Read the following sections in order.

1. **Registrations.** One code per component in registration order. Bits
   0–15 hold the width in words, bit 16 selects sparse storage, and higher
   bits must be zero. Then read one code per relation in registration order.
   `0` means Many, `1` Exclusive and `2` Tree. Repeated layouts or kinds
   produce distinct keys.
2. **Slots.** One nonzero generation per allocated slot, in index order.
   The allocated count must fit the world slot limit.
3. **Tables.** In creation order, each table starts with its column count
   and row count, then the strictly increasing list of table component IDs.
   `0xffffffff` denotes the private zero-width prefab marker and sorts last.
   The first table has the empty signature. Each signature occurs once,
   including those with no rows. Each packed row gives its slot index
   followed by a record per column in signature order. Each live slot
   occurs exactly once across all rows.
4. **Free stack.** Read the free indices in next-spawn-first order. They
   must be distinct, absent from live rows and at generation 2 or higher.
   A free slot at `0xffffffff` has one remaining lifetime. Slots absent
   from both the rows and free stack are retired and must have generation
   `0xffffffff`.
5. **Sparse pools.** Visit sparse registrations in component order. Each
   pool begins with a member count. Each packed member gives its live
   slot index and one record. A slot occurs at most once in a pool.
6. **Sparse membership order.** Visit slots in increasing order. For each
   slot with `k` sparse records, read exactly `k` component IDs in linked
   membership order, head first. The IDs must permute precisely that slot's
   sparse keys. There is no second count. This preserves both membership
   traversal and packed pool order through swap removal and instantiation.
7. **Pairs.** Read the declared number of triples, each containing source
   slot, relation ID and target slot. Both endpoints must be live. A triple
   may occur only once. Exclusive and Tree allow at most one target per
   source and relation. Every Tree relation must be acyclic, including
   rejection of self-links. There are no trailing fields.

### Ordering pairs

Appending each triple to the source's outgoing list and the target's
incoming list reconstructs both orders, even across different kinds.
To make the stream unique, initialize a FIFO with all edges that head
both lists, in increasing source slot order. Emit the front edge, advance
both heads, and enqueue any newly eligible outgoing successor followed
by any newly eligible incoming successor. Enqueue a shared successor once.
Repeat until empty. A decoder verifies that this traversal reproduces the
input order. The format carries no internal edge IDs or neighbor pointers.

## Verification

The [228-byte golden vector](../pkg/becs/checkpoint/format_tests.blood)
includes a schema ID and cursor, a free slot, dense and
sparse records, a tag and two relations. The smallest checkpoint is 60
bytes including the empty table. The [fault probes](../pkg/becs/checkpoint/limits_tests.blood)
cover byte and resource limits, duplicate membership and malformed graphs.
The [seeded tests](../pkg/becs/checkpoint/model_tests.blood) compare repeated
reloads with a flat model and mutate the golden input.

```sh
blood test --release -k "portable checkpoint"
blood test --release --seeds 64 -k "portable checkpoint seeded"
blood build checkpoint --release --emit cdylib --target wasm32-unknown-unknown -o target/becs-checkpoint.wasm
node examples/checkpoint/check.mjs
```

Create `target/` first if needed. The last two commands require Clang with a
WebAssembly backend, `wasm-ld` and Node.js. Set `BLOOD_CC` and `BLOOD_WASM_LD`
to those tools when necessary. Only the example declares an export. The
script checks for zero host imports, exercises truncated input and the byte
limit, and checks the same position-weighted byte sum (`220716`) as the
native consumer.

### High-churn replay across builds

The [trace client](../examples/probes/trace.blood) mixes exclusive links,
trees and many-target relations with sparse edits, recycling, snapshots
and compaction. Each of eight seeds runs 48 steps of 700 operations on
2,048 entities. The client decodes and re-encodes every image before
emitting it. The [verifier](../benchmarks/trace.py) checks the byte count
and SHA-256 digest of the entire stream against v1 from the `a7a36bd` core.
This keeps a 60,753,752-byte regression fixture out of the repository.

```sh
blood build probes.trace.main --release -o target/trace
blood build probes.trace.wasi.main --release --target wasm32-wasip1 -o target/trace.wasm
python benchmarks/trace.py --becs target/trace --wasi target/trace.wasm
```

Omit the WASI build and `--wasi` argument for a native-only check. On
Windows append `.exe` to the native path. Use `--baseline PATH` to check
the same native client built against an older core. All outputs are binary.
The verifier reads them through a pipe.

## Exchange a live scene between hosts

The [bridge](../examples/checkpoint/bridge.blood) uses typed coordinates and
velocities, sparse pause tags, exclusive links and a recycled slot. The two
hosts start independently and exchange their byte images after each of eight
steps. The [driver](../examples/checkpoint/exchange.py) compares the full
images byte for byte, checks each step changes the state and rejects damaged
frames on both hosts. This exercises the simulation and allocator in addition
to the format's fixed vector.

On Windows with a WebAssembly-capable toolchain, run these commands from the
repository root. Choose the native compiler for the DLL before setting
`BLOOD_CC` for WebAssembly if you have different toolchains.

```sh
blood build checkpoint --release --emit cdylib -o target/checkpoint.dll
blood build checkpoint --release --emit cdylib --target wasm32-unknown-unknown -o target/becs-checkpoint.wasm
python examples/checkpoint/exchange.py target/checkpoint.dll target/becs-checkpoint.wasm
```

On Linux, `sh tools/check-portable.sh` includes the exchange and both
WebAssembly movement tests. The exported functions belong to the example
and assume its exact schema. They are separate from the core package.
