import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const file = process.argv[2] ?? "target/becs-checkpoint.wasm";
const module = await WebAssembly.compile(await readFile(file));
assert.deepEqual(WebAssembly.Module.imports(module), []);
const instance = await WebAssembly.instantiate(module);
instance.exports.__wasm_call_ctors?.();
const run = instance.exports.becs_checkpoint;
assert.equal(run(227), 0n);
assert.equal(run(228), 220716n);
assert.equal(run(0xffffffff), 220716n);
assert.equal(run(228), 220716n);
console.log("Checkpoint v1 round trip and limits passed with no host imports.");
