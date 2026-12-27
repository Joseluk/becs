# Verification milestones

Each milestone below has a local check. Run commands from the workspace
root with Blood 0.0.23. The [README](../README.md#status) links the APIs,
examples and behavior tests.

## Current gates

| Area | How to check | Passing result |
|---|---|---|
| Package boundary | `python tools/check_api.py` | README example passes. Private construction, invalidated views and conflicting borrows fail to compile. |
| Identity | `blood test --release -k "slot"` | No stale handle becomes live after reuse or generation exhaustion |
| Storage and queries | `blood test --release --seeds 64 -k "mixed storage" -k "lazy and per-row"` | The flat model and the eager change model agree with the world |
| Mixed workload | `blood test --release -k "32768 entities"` | 128 layouts, 258 component types, a deferred purge, full slot reuse and exact survivor data |
| Graph | `blood test --release --seeds 64 -k "adjacency matrix"` | Forward and reverse edges agree with the independent matrix |
| Structural behavior | [Run the contract clients](../benchmarks/reference/README.md#shared-behavior-with-flecs) | All 64 checkpoints agree with Python and Flecs |
| Scheduling | `blood test --release -k "pooled" -k "barriers"` | Stage visibility, report IDs and command order agree with the tests |
| Replay | `blood test --release -k "checkpoint" -k "snapshot" -k "replay"` | Independent restores preserve handles, plans, links and component values |
| Portability | [Run the movement example](../examples/movement/README.md) | Native, WASI and freestanding WebAssembly agree on fixed integer outputs |
| Comparisons | [Repeat the samples](../benchmarks/results/README.md) | Every row passes the model before any timing comparison |

## Additional checks

* [Typed records](records.md) support checked automatic codecs, optional
  fields and two outputs. `blood run records.main --release` exercises a client.
  `python tools/check_api.py` tests the README and rejects invalid uses.
* [Capacity management](memory.md) includes a repeatable unload and refill
  probe. A separate [million-edge round trip](../examples/probes/README.md#large-world-and-clear)
  verifies a 44,000,088-byte image, checks every link and clears the restored world.
* [Portable checkpoints](checkpoints.md) have a fixed vector, schema and
  resource checks, a native–WebAssembly exchange and a [384-image replay
  check](checkpoints.md#high-churn-replay-across-builds). Use
  `blood test --release --seeds 64 -k "portable checkpoint seeded"`.
* [Query probes](../examples/probes/README.md) compare before and after the
  planner changes. [Multi-library workloads](../benchmarks/workloads/README.md)
  compare every final row in sparse, relationship and fragmented scenes.
  The [sample archive](../benchmarks/results/4686d02/README.md) includes
  paired timings and a second run with the same executables.
* [High churn](../examples/probes/README.md#density-and-allocation-costs)
  varies score coverage and incoming links per target. The runner checks
  weighted sums and visits, separates setup, edits and traversal, and
  reports allocation volume and peak resident memory. Test packed order
  across block boundaries with `blood test --release --seeds 64 -k "packed retargeting"`.
* The [platform scripts](../CONTRIBUTING.md#platform-checks) cover WebAssembly,
  the Android arm64 export and Apple's SDKs. Linking, simulator testing and
  physical-device measurements are separate checks.

## Next milestones

1. **Physical devices.** Run the same movement and checkpoint fixtures on
   iPhone and Android hardware. Verify exported call boundaries, cold start,
   teardown, memory pressure and identical integer outputs. Record device,
   OS, toolchain and exact commands.
2. **Long-running churn.** Measure uneven target popularity, mixed relation
   keys and repeated growth and shrinkage on memory-constrained hosts.
   Record tail latency of edits that allocate a block or merge neighbors.
   Keep the order, memory and zero-allocation checks for warmed paths.
3. **Change propagation.** Measure the cost of advancing external projections
   with many independent readers. Validate complete recovery after history
   overrun, retargeting and replay across schema revisions.
4. **Long-lived save formats.** Add migration fixtures before introducing a
   second checkpoint version. Keep the v1 golden vector and reject incompatible
   schema changes without partially adopting a world.
5. **Schedule diagnostics.** Explore declared versus observed accesses and
   report accidental structural dependencies without adding release overhead.
   Compare exact serial and staged trajectories across different host pool sizes.

Timing results apply only to their recorded scene and host. Correctness gates
do not establish a performance ranking.
