# Headless movement

Run from the repository root with Blood 0.0.23.

```sh
blood run movement.main --release -- 100000 120
```

The first six numbers are independent of timing. For this input they are
`100000 120 75000 51031608 12796895 52075383449`. The two remaining fields
are measured setup and total stepping time in nanoseconds.
The [protocol](../../benchmarks/reference/README.md) defines the scene,
the independent model and how to repeat all four implementations.

The [simulation](scene.blood) uses signed 32-bit integer coordinates. The
world contains two archetypes with positions. Only three of every four entities
have velocity. Each tick adds velocity to position once. There is no window,
input stream, frame time, random number generator or renderer. The tests
compare every position on a small scene and compare totals across batch sizes
and different inputs, including a stationary-only world.

The CLI validates `1 <= N <= 1000000` and `1 <= T <= 10000`. Across that
range, the largest absolute x and y coordinates are bounded by 31023 and
50256. Only the private integration loop uses wrapping arithmetic to allow
automatic vectorization. No valid input can reach signed 32-bit overflow.
The [tests](scene_tests.blood) compare each velocity at the last allowed
step to checked scalar arithmetic. The library keeps its normal checked
arithmetic independently of this example.

## WebAssembly

The [WASI entry](wasi.blood) runs 1025 entities for 7 ticks in batches of 64.
It needs only standard output. With LLVM including the WebAssembly target,
`wasm-ld` and Node.js 22, run the following from the root.

```sh
blood run movement.wasi.main --release
blood build movement.wasi.main --release --target wasm32-wasip1 -o target/becs-movement.wasm
node tools/run-wasi.mjs
```

Both runs should print `1025 768 523755 130805 380211784`. Set `BLOOD_CC` and
`BLOOD_WASM_LD` to the appropriate executables if your default Clang lacks
the WebAssembly backend.

## Embedding

The [smoke-test export](embed.blood) takes unsigned 32-bit entity and tick
counts and returns the signed 64-bit sum of squares. Invalid inputs return
`-1`. Only this example package declares an FFI export. The ECS package
requires no FFI or host capabilities.

For a browser-compatible module without WASI, build and run the test under
Node.js. The test also checks that the module imports no host symbols.

```sh
blood build movement --release --emit cdylib --target wasm32-unknown-unknown -o target/becs-web.wasm
node tools/check-web.mjs
```

In a browser, instantiate the module with `WebAssembly.instantiate` and call
`instance.exports.becs_motion_squared(1025, 7)` to obtain `380211784n`.
If `__wasm_call_ctors` is exported, call it once before the first invocation.

For a desktop embedding, generate the C header and a shared library. This
Windows example uses Python to call the exported function and check the
runtime trap code. Use the platform library extension on other hosts.

```sh
blood build movement --release --emit cdylib --emit-header target/becs-embed.h -o target/becs-embed.dll
python tools/check_embed.py target/becs-embed.dll
```

On an Apple development host with the iPhoneOS SDK, the corresponding
static-library build is `blood build movement --release --emit staticlib --target ios-arm64 -o target/libbecs-smoke.a`.
Verify the export on the device before relying on that target.
