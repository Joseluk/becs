# Scheduling systems

`becs.Schedule<K>` groups systems into ordered stages. Give each resource a
key of type `K: Eq + Copy`. Two systems conflict if they share a key and at
least one writes it. Conflicting systems run in registration order. Readers
can share a stage, and an independent system can join an earlier stage.

## Plan once and run each frame

The caller owns the system code and the data. Here an update writes position,
a draw reads it, and an independent audio update writes another resource.

```blood
let plan = becs.Schedule.new<u32>()
let position: u32 = 1
let audio: u32 = 2
let update = plan.add([], [position])
let draw = plan.add([position], [])
let mix = plan.add([], [audio])

let order: Vec<becs.SystemId> = []
plan.run { id => order.push(id) }
assert order[0] == update && order[1] == mix && order[2] == draw
```

`run` calls the callback **serially** in increasing stage order, then in
registration order within each stage. Use the ID to dispatch to a function
or use `id.index()` to look it up in your own table. A failing callback stops
the run and propagates its failure. Earlier effects remain. Running the plan
again starts at the beginning.

| Call | Contract |
|---|---|
| `plan.add(reads, writes) -> SystemId` | Borrow two key slices and append one system. Empty lists and duplicates are valid. A write covers a read of the same key. |
| `plan.add_after(reads, writes, predecessors) -> Option<SystemId>` | Also wait for all listed IDs. An out-of-range index returns `.None` without changing the plan. |
| `plan.len() -> u64`, `plan.is_empty() -> bool` | Count registered systems. Each registration gets a new ID, even with identical accesses. |
| `id.index() -> u64` | Stable, zero-based position in registration order. |
| `plan.stage_count() -> u64` | Count nonempty stages. An empty plan has zero. |
| `plan.barrier()` | Place all future registrations after the current stages. Repeated barriers add no empty stage. |
| `plan.stage(i) -> Option<[SystemId]>` | Borrow a read-only slice of IDs. Indices start at zero. Out of range gives `.None`. |

Use `add_after` for sequencing that access alone cannot express. For example,
`plan.add_after([], [], [draw, mix])` places a frame marker after both
systems. Dependencies can only point to earlier registrations, so cycles
cannot arise. Keep IDs with their own plan. Equal indices from different
plans compare equal, and the scheduler cannot detect that mix-up.
Appending leaves prior assignments intact. Rebuild to change declarations
or remove a system.

## How stages are chosen

Each system takes the earliest stage after all its conflicts and explicit
predecessors. For each key, a reader waits for the highest stage containing
a writer. A writer waits for the highest stage containing **any** access.
The highest reader stage can belong to an earlier registration if that
reader also had to wait for another key. The planner checks every constraint
before recording the new accesses, so duplicate keys cannot create a
dependency on the system itself.

Planning looks up each declared key in a table of distinct keys by equality.
With a fixed set of resource types this takes linear time in registrations,
access entries and explicit dependencies. With a fresh key per system the
lookup cost can become quadratic. Use keys for shared resources or component
types, and reuse the plan. Space grows with systems, distinct keys and the
largest single access list. Running visits each ID once without looking up keys.

## Parallel reads and ordered edits

Implement `becs.Systems` on a context. Its
`evaluate(context, world, id) -> becs.Commands` method reads an immutable
world and returns an owned [command buffer](replay.md).

* `plan.run_deferred(mut world, systems)` runs the stages serially in the
  capability-free core. It requires no task layer.
* For concurrent evaluation add [becs_tasks](../pkg/becs_tasks/), grant
  it `.Scheduler` and use a shareable context. The caller supplies the task
  layer. With `std.tasks.PoolTasks`, the adapter uses `std.tasks.par_map`
  for the systems of each stage.

```blood
let reports = provide { std.tasks.PoolTasks } {
    becs_tasks.run(plan, mut world, systems)
}
```

In earlier development revisions, `run_deferred` itself required a task
layer. Change that call to `becs_tasks.run` to retain parallel execution.
Keeping the task capability in the adapter lets a standalone consumer
import the core from Git without any host grants.

Each system sees the same state at the beginning of its stage. All the
stage's tasks finish before any command runs. Flush then visits buffers in
registration order. The next stage sees their cumulative effects. The
returned `SystemReport` values follow that same stage and registration order.
Read `result.id` and `result.commands` together. The position in the result
vector can differ from the system's registration index. Rejected
commands are reported and the remaining commands still run. A system that
needs a prior write must declare that dependency. Include structural changes,
relationships and any other shared resources in the keys you choose.

Adding a table component to one entity can change the first row in another
system's query, even when the systems declare different component keys.
Use `plan.barrier()` after structural edits if a later phase needs to see
their effect. Alternatively, declare a shared structural resource or select
by canonical identity with `world.ordered(query)`. Compare the pooled mode
to the same staged algorithm with an inline layer. An immediate serial
callback can observe intermediate state within a stage.

This mode allocates command buffers and reports. For a streaming in-place
kernel, use the direct batch API. The [stage tests](../pkg/becs_tasks/runner_tests.blood)
exercise the same chains and independent groups with an inline and a
pooled layer, including the order of change versions.
The [consumer example](../examples/lifecycle/stage_tests.blood) projects two
different components from a single cached query. It puts batch iteration in
a free function so that the capturing callback is outside the trait method,
as required by Blood 0.0.23.

## Installing the adapter

In the becs workspace, add `Dep { name: "becs_tasks", caps: [.Scheduler] }`
alongside the core dependency. For Git consumers, add this entry to the
`deps` in the [pinned core manifest](../README.md#install-from-git) and set
the application package's `caps` to `[.Scheduler]`. Use the same revision for
both paths.

```blood
Dep {
    name: "becs_tasks"
    source: .Git {
        url: "https://github.com/Joseluk/becs.git"
        rev: "ac9fbd7c2043cede25c5237c2ba5c1225a2a68f3"
        path: "pkg/becs_tasks"
    }
    caps: [.Scheduler]
}
```

Run `blood pkg lock` after updating the dependencies. The
[consumer test](../examples/lifecycle/stage_tests.blood) compares serialized
worlds after running the same systems through the serial and pooled paths.

## External execution

Iterate `0..plan.stage_count()` and read each `plan.stage(i)`. Finish all
work in one stage and make its writes visible before starting the next.
The stage iterator starts no threads. The plan cannot verify declarations
or make a world safe to share. Account for aliases, structural changes, deferred effects
and shared state outside the world. In particular, different component keys
do not grant independent mutable access to the same world. Keep execution
serial unless the executor can enforce safe access and synchronization.
Concurrent completion order and side effects can vary even for a fixed plan.

## References

[Flecs pipelines](https://www.flecs.dev/flecs/Systems.html#pipelines) select
systems through a query. Here a caller can plan work before a world exists.
The design follows Bevy's idea of [access compatibility](https://docs.rs/bevy_ecs/latest/bevy_ecs/query/struct.Access.html#method.is_compatible).
Bevy provides [ordering constraints and ambiguity controls](https://docs.rs/bevy_ecs/latest/bevy_ecs/schedule/trait.IntoScheduleConfigs.html)
for systems whose relative order matters. In becs, registration already
orders every conflicting pair, and callers declare the keys directly.
