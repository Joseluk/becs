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
the instance intact. Relationships stay on the template. Attach any desired
relationships explicitly after creation. This gives each entity its own values
and avoids implicit hierarchy traversal. Inheritance, overrides and instancing
a hierarchy of children are outside this API.

See the [prefab tests](../pkg/becs/prefab_tests.blood) for cache membership,
deep component copies, templates with no values and capacity failure.
