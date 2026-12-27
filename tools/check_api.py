"""Exercise the public borrow and identity boundaries with the pinned Blood compiler."""

from pathlib import Path
import shutil
import subprocess
import tempfile


SAMPLES = {
    "valid": """
pub fn check(w: becs.World, e: becs.Entity) -> bool { w.alive(e) }
pub fn forward(w: becs.World, r: becs.Relation, e: becs.Entity, visit: becs.Entity -> ()) -> u64 {
    w.each_source(r, e, visit)
}
""",
    "edit_while_visiting_sources": """
pub fn illegal(mut w: becs.World, r: becs.Relation, e: becs.Entity) {
    let _ = w.each_source(r, e) { source => let _ = w.despawn(source) }
}
""",
    "sparse_batch_escape": """
pub fn illegal(w: becs.World, q: becs.Query, key: becs.Component) -> u64 {
    let saved: Option<[u64]> = .None
    let _ = w.each_sparse(q, key, 64) { _, words => saved = .Some(words) }
    let .Some(values) = saved else { return 0 }
    values[0]
}
""",
    "edit_during_sparse_update": """
pub fn illegal(mut w: becs.World, q: becs.Query, key: becs.Component) {
    let _ = w.update_sparse(q, key, 32) { ids, mut _ => let _ = w.remove(ids[0], key) }
}
""",
    "overwrite_from_live_record": """
pub fn illegal(mut w: becs.World, e: becs.Entity, key: becs.Component) {
    let .Some(words) = w.get_words(e, key) else { return }
    let _ = w.set_words(e, key, words)
}
""",
    "private_slot": """
pub fn illegal(e: becs.Entity) -> u32 { e.slot }
""",
    "private_fields": """
pub fn illegal() -> becs.Entity { becs.Entity { slot: 1, version: 1 } }
""",
    "record_after_delete": """
pub fn illegal(mut w: becs.World, e: becs.Entity, key: becs.Component) -> u64 {
    let .Some(values) = w.get_words(e, key) else { return 0 }
    w.despawn(e)
    values[0]
}
""",
    "edit_while_reading": """
pub fn illegal(mut w: becs.World, query: becs.Query) {
    w.each(query, 4) { b =>
        for e in b.entities() { w.despawn(e) }
    }
    ()
}
""",
    "edit_while_writing": """
pub fn illegal(mut w: becs.World, query: becs.Query, key: becs.Component) {
    w.update(query, key, 4) { b, mut values =>
        for e in b.entities() { w.despawn(e) }
        values[0] = 9
    }
    ()
}
""",
    "batch_escape": """
pub fn illegal(w: becs.World, query: becs.Query, key: becs.Component) -> u64 {
    let result: Option<[u64]> = .None
    w.each(query, 4) { b => result = b.column(key) }
    let .Some(record) = result else { return 0 }
    record[0]
}
""",
    "readonly_mutation": """
pub fn illegal(w: becs.World, query: becs.Query, key: becs.Component) {
    w.each(query, 4) { b =>
        if b.column(key) is .Some(data) { data[0] = 5 }
    }
    ()
}
""",
    "second_output_escape": """
pub fn illegal(mut w: becs.World, q: becs.Query, x: becs.Component, y: becs.Component) -> u64 {
    let saved: Option<[u64]> = .None
    w.update_two(q, x, y, 4) { _, mut _, mut right => saved = .Some(right[..]) }
    let .Some(words) = saved else { return 0 }
    words[0]
}
""",
    "typed_edit_while_writing": """
@derive(Copy, becs.Record)
pub struct Point { x: u64 }
pub fn illegal(mut w: becs.World, q: becs.Query, a: becs.RecordKey<Point>, b: becs.RecordKey<Point>) {
    a.update_with(mut w, q, b, 4) { batch, row, mut x, mut y =>
        x.x = y.x
        let _ = w.despawn(batch.entities()[row])
    }
    ()
}
""",
    "non_owning_record": """
@derive(becs.Record)
pub struct Borrowed { field: view u64 }
""",
    "single_record_escape": """
pub fn illegal(mut w: becs.World, e: becs.Entity, key: becs.Component) -> u64 {
    let saved: Option<[u64]> = .None
    w.edit(e, key) { mut data => saved = .Some(data[..]) }
    let .Some(words) = saved else { return 0 }
    words[0]
}
""",
}

EXPECTED = {
    "edit_while_visiting_sources": "call_aliases",
    "sparse_batch_escape": "view_escapes",
    "edit_during_sparse_update": "call_aliases",
    "overwrite_from_live_record": "call_aliases",
    "private_slot": "sealed_field_read",
    "private_fields": "privacy_violation",
    "record_after_delete": "live_view",
    "edit_while_reading": "call_aliases",
    "edit_while_writing": "call_aliases",
    "batch_escape": "view_escapes",
    "readonly_mutation": "cannot_mutate_immutable_borrow",
    "second_output_escape": "view_escapes",
    "typed_edit_while_writing": "live_view",
    "non_owning_record": "Record fields must own their values",
    "single_record_escape": "view_escapes",
}


def main():
    root = Path(__file__).resolve().parents[1]
    (root / "target").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root / "target") as tmp:
        project = Path(tmp)
        (project / "workspace.blood").write_text(
            'Workspace { members: ["becs", "consumer", "demo"] }\n', encoding="utf-8"
        )
        shutil.copytree(root / "pkg" / "becs", project / "becs")
        consumer = project / "consumer"
        consumer.mkdir()
        (consumer / "package.blood").write_text(
            'Package { name: "consumer", src: ".", caps: [], deps: [Dep { name: "becs" }] }\n',
            encoding="utf-8",
        )
        demo = project / "demo"
        demo.mkdir()
        (demo / "package.blood").write_text(
            'Package { name: "demo", src: ".", caps: [], deps: [Dep { name: "becs" }] }\n',
            encoding="utf-8",
        )
        readme = (root / "README.md").read_text(encoding="utf-8")
        example = readme.partition("```blood\n")[2].partition("```")[0]
        if not example.startswith("namespace demo\n"):
            raise SystemExit("Expected a complete Blood demo in the README.")
        (demo / "demo_tests.blood").write_text(example, encoding="utf-8")
        for name, body in SAMPLES.items():
            (consumer / "lib.blood").write_text("namespace consumer\n" + body, encoding="utf-8")
            check = subprocess.run(
                ["blood", "check", "--no-color"], cwd=project, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace"
            )
            if name == "valid":
                if check.returncode:
                    raise SystemExit(f"Consumer control case failed.\n{check.stdout}")
                subprocess.run(
                    ["blood", "test", "--release", "-k", "move by one step"],
                    cwd=project, check=True,
                )
            elif check.returncode != 1 or EXPECTED[name] not in check.stdout:
                raise SystemExit(f"Expected {EXPECTED[name]} for {name}.\n{check.stdout}")
            print(f"{name} passed")


if __name__ == "__main__":
    main()
