# Relations

A directed pair consists of a full source handle, a world-local relationship key
and a full target handle. For example, link a child to its parent.

```blood
let parent = world.relation(.Tree)
assert world.link(child, parent, root)
assert world.target(child, parent) == .Some(root)
let children = world.query(becs.Filter.new().pair(parent, root))
```

| Kind | Cardinality per source | Behavior |
|---|---|---|
| `.Many` | Zero or more | Each distinct pair appears once. Self-links are legal. |
| `.Exclusive` | Zero or one | A new target replaces the previous target for this relation. |
| `.Tree` | Zero or one | As above, with self-links and cycles rejected before replacement. |

`link` and `unlink` return booleans. A duplicate link succeeds without moving the
edge. Unlinking a missing pair fails. Stale endpoints cannot modify the graph.
`has_pair(source, key, target)` queries one edge. `target(source, key)` returns
an optional target for an exclusive or tree relation. Use `each_target(source,
key)` or `each_source(key, target)` to iterate adjacency in insertion order.
The callbacks borrow the world. `pair_count()` counts all live edges.
`in_degree(e)` and `out_degree(e)` count incoming and outgoing links across
all relation kinds in constant expected time. A self-link contributes one
to each count. A stale entity has zero links.

Use `Filter.pair(key, target)` to require a specific target generation, or
`Filter.related(key)` to require any target. Each source occurs at most once.
The latter is an existential filter. Enumerate edges with `each_target` when
the unit of work is the pair. For a known target with few incoming edges,
`each_source` avoids a scan of all matching table rows.

`without_pair(key, target)` excludes one specific target generation, allowing
links to other targets. `unrelated(key)` requires no outgoing links of that
kind. Once a target is deleted, excluding its old handle allows every source,
including entities linked to a new generation of the same slot.

## Parent-first traversal

`world.walk_tree(root, parent) { node => ... }` visits the selected root,
then each level in sibling insertion order. Each `TreeNode` has an entity,
an optional parent and a depth. The selected root starts at depth zero with
no parent, even if it is part of a larger tree. Return `.Continue`,
`.SkipChildren` to prune that branch, or `.Stop` to finish immediately.
The return value counts nodes passed to the callback. Walking a stale root
or a non-tree relation visits nothing. Traversal follows explicit links,
including any templates.

For repeated passes, keep a `becs.TreeWalk.new()` and call
`walk.visit(world, root, parent)` with the same callback. The walker reuses
two level buffers. The [tree tests](../pkg/becs/relation/tree_tests.blood)
exercise early termination, the allocation budget for a warmed walk and a
chain of depth 8192.

`world.is_descendant(e, parent, ancestor)` checks strict ancestry.
`world.find_up(e, parent, key)` returns the nearest owner of a component,
starting with `e` and walking to the root. Read its data through the
ordinary APIs. Neither operation copies the component or changes a query.

## Removal and costs

`despawn(e)` detaches incoming and outgoing links. Neighbors survive.
`despawn_tree(root, parent)` removes the root and all descendants reachable by
that one tree key, breadth first, and returns their count. A stale root or a
different relation kind returns zero. This explicit choice differs from the
automatic cascade on [Flecs ChildOf](https://www.flecs.dev/flecs/Relationships.html).
General tree links in becs are useful even when parent and child have separate
owners. Reusing an entity index never restores old pairs.

Flecs can store pairs in archetype signatures. Here target churn leaves the
component tables alone. A compact direct index covers common low slot numbers.
Isolated high endpoints use a map until enough slots become connected.
Multiple-target links have a pair index. A single exclusive link is its own
lookup, with a second index only when a source has multiple outgoing edges.
Retargeting reuses the edge and moves it to the end of both adjacency lists.
For a single exclusive or tree link, the direct index can hold the destination
including its generation. Linking a second edge to that source restores the
ordinary list representation. Removal visits only incident edges. Tree
validation may walk up to the depth of the proposed parent.

### Reading busy targets

The first 63 incoming links use the fields in the edges themselves. At 64,
the target switches to blocks of 64 source handles and edge IDs. The same
blocks serve every key for that target. Each block records one key and a
mask of exceptions. The recorded key selects all its live rows directly.
Other queries inspect only the exceptions. A second bit mask skips holes
in insertion order. Traversal allocates nothing.

Moving a source between two established blocks clears one bit and appends
at the tail. It never fills an interior hole with a newer neighbor. A block
that empties returns to a shared free list. Adjacent blocks with at most
16 live entries each merge in order. A target that shrinks to 16 incoming
links goes back to ordinary links. These transitions do bounded local work.
Storage growth can still reallocate. See [the counters](memory.md) for the
extra space used by this index.

Edge slots, free blocks and the physical position of an incoming row are
private. Both orders survive compaction and checkpoint exchange. In the
[retargeting workload](../benchmarks/workloads/README.md#relations) the
EnTT client instead keeps per-target vectors and repairs a displaced entry
after swap removal. That client can change the order of surviving sources.

The [tests](../pkg/becs/relation/relation_tests.blood) compare forward and
reverse adjacency with a matrix through additions, replacements, deletions and
recycling. A deep chain exercises cycle checks and iterative removal.
The [source tests](../pkg/becs/relation/sources_tests.blood) cover mixed
blocks, shrinking, final generations and a seeded retargeting model.
