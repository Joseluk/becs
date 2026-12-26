// Exercise the browser-compatible module without any WASI imports.
import { readFile } from "node:fs/promises";
import assert from "node:assert/strict";

const file = process.argv[2] ?? "target/becs-web.wasm";
const module = await WebAssembly.compile(await readFile(file));
assert.deepEqual(WebAssembly.Module.imports(module), []);
const instance = await WebAssembly.instantiate(module);
instance.exports.__wasm_call_ctors?.();
const run = instance.exports.becs_motion_squared;
assert.equal(run(0, 1), -1n);
assert.equal(run(1, 0), -1n);
assert.equal(run(1, 1), 0n);
assert.equal(run(5, 2), 116n);
assert.equal(run(1025, 7), 380211784n);
assert.equal(run(100000, 120), 52075383449n);
assert.equal(run(1025, 7), 380211784n);
console.log("WebAssembly movement results match with no host imports.");
