// Read one image from stdin and write the next one to stdout. Empty input
// requests the seed. A rejected nonempty image produces no output.
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";

const module = await WebAssembly.compile(readFileSync(process.argv[2]));
assert.deepEqual(WebAssembly.Module.imports(module), []);
const { exports: api } = await WebAssembly.instantiate(module);
api.__wasm_call_ctors?.();

const limit = 262144;
const frame = readFileSync(0);
assert.ok(frame.length <= limit);
const source = api.blood_alloc(limit, 16) >>> 0;
const output = api.blood_alloc(limit, 16) >>> 0;
assert.ok(source && output && source !== output);

try {
    new Uint8Array(api.memory.buffer, source, frame.length).set(frame);
    const length = frame.length
        ? api.becs_checkpoint_step(source, frame.length, output, limit)
        : api.becs_checkpoint_seed(output, limit);
    assert.ok(length >= 0 && length <= limit);
    // Allocation may have grown memory during the call. Retake the view
    // and copy the result before freeing the WebAssembly buffers.
    process.stdout.write(Buffer.from(new Uint8Array(api.memory.buffer, output, length)));
} finally {
    api.blood_free(output, limit);
    api.blood_free(source, limit);
}
