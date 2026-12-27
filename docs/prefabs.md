# Prefabs

Use `world.prefab()` to create a template. It returns an optional entity under
the same limit and generation rules as `spawn`. Set table and sparse components
with the ordinary APIs. `world.instantiate(template)` returns a new ordinary
entity with a copy of the current values and tags. Missing, stale or ordinary
templates and exhausted capacity return `.None`.

```blood
let .Some(template) = world.prefab() else { return }
assert world.set(template, speed, 5)
let .Some(instance) = world.instantiate(template) else { return }
assert world.set(template, speed, 8)
assert world.get(instance, speed) == .Some(5)
```

Templates count in `world.len()`. Like [Flecs prefabs](https://www.flecs.dev/flecs/PrefabsManual.html),
they are excluded from normal queries. Chain `include_prefabs()` to include
them or `prefabs_only()` to select just templates. `world.is_prefab(e)` also
checks liveness.

The copy has new change stamps. Later edits and deletion of the template leave
the instance intact. A single `instantiate` leaves all relationships on the
template. Attach any desired relationships explicitly after creation.
There is no automatic inheritance or override resolution.

## Copying a hierarchy

`world.instantiate_tree(root, parent)` creates a complete subtree in
breadth-first order when every node is a prefab and the selected relation
is a tree. It validates the entire request and slot capacity before spawning.
Failure returns `.None` with no partial copies. Success gives an ordered
vector of `Instance` records. Each one contains `template` and `entity`,
with the new root first. Only the chosen tree links inside the subtree are
recreated. The root receives no external parent. Other links and raw
references in application words are not remapped automatically. Use the
returned mapping when the application needs to rewrite those references.

See the [prefab tests](../pkg/becs/prefab_tests.blood) for cache membership,
deep component copies, templates with no values and capacity failure.
The [subtree tests](../pkg/becs/prefab_tree_tests.blood) verify parent mapping,
isolation, all-or-nothing capacity checks and cleanup.
