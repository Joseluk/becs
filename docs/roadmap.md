# Verification milestones

Each milestone below has a local check. Run commands from the workspace
root with Blood 0.0.23. The [README](../README.md#status) links the APIs,
examples and behavior tests.

## Current gates

| Area | How to check | Passing result |
|---|---|---|
| Package boundary | `python tools/check_api.py` | Valid consumer accepted, private construction, stale views and conflicting borrows rejected by the compiler |
| Identity | `blood test --release -k "slot"` | No stale handle becomes live after reuse or generation exhaustion |
| Storage and queries | `blood test --release --seeds 64 -k "mixed storage" -k "lazy and per-row"` | The flat model and the eager change model agree with the world |
| Mixed workload | `blood test --release -k "32768 entities"` | 128 layouts, 258 component types, a deferred purge, full slot reuse and exact survivor data |
| Graph | `blood test --release --seeds 64 -k "adjacency matrix"` | Forward and reverse edges agree with the independent matrix |
| Structural behavior | [Run the contract clients](../benchmarks/reference/README.md#shared-behavior-with-flecs) | All 64 checkpoints agree with Python and Flecs |
| Scheduling | `blood test --release -k "pooled" -k "barriers"` | Stage visibility, report IDs and command order agree with the tests |
| Replay | `blood test --release -k "checkpoint" -k "snapshot" -k "replay"` | Independent restores preserve handles, plans, links and component values |
| Portability | [Run the movement example](../examples/movement/README.md) | Native, WASI and freestanding WebAssembly agree on fixed integer outputs |
| Comparisons | [Repeat the samples](../benchmarks/results/README.md) | Every row passes the model before any timing comparison |

## Next milestones

1. **Mobile integration.** Build the static example for an Apple device and
   simulator using the appropriate SDKs. Compare the returned integer sums to
   the portable module, then exercise context startup, repeated calls and
   teardown. Record SDK, device, memory use and command lines. Android native
   support depends on toolchain availability.
2. **Long-running worlds.** Measure memory and query latency through repeated
   creation and retirement of many distinct archetypes. Compare retaining
   empty tables to reclaiming them. Require identical entity order, cached
   query results and replay traces across any reclamation strategy.
3. **More query shapes.** Add disjunction and optional typed multi-word access
   with exact semantics for absent fields. Check them against generated
   entity-by-entity predicates, including sparse and relation terms. Keep the
   current dense path allocation-free.
4. **Portable checkpoints.** Define a versioned schema and explicitly map world
   and application identities before adding persistence. Accept a format only
   after round trips on native and WebAssembly, rejection of malformed input
   without partial restoration, and deterministic replay from the decoded state.
5. **Broader comparisons.** Add high-churn sparse workloads and relation fan-out
   to the external clients. Check resulting identities, values and adjacency
   before timing. Report construction, iteration, mutation and memory separately.

The existing measurements cover steady integer movement. The mixed workload
and graph checks are correctness tests. No timing claims are made for them.
