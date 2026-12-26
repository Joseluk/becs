// Run the fixed movement scene with no filesystem, environment or network grants.
import { readFile } from "node:fs/promises";
import { WASI } from "node:wasi";

const file = process.argv[2] ?? "target/becs-movement.wasm";
const wasi = new WASI({ version: "preview1" });
const module = await WebAssembly.compile(await readFile(file));
const instance = await WebAssembly.instantiate(module, wasi.getImportObject());
process.exitCode = wasi.start(instance);
