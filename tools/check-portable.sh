#!/bin/sh
# Linux CI and local development. Requires LLVM with WebAssembly, LLD and Node.js.
set -eu
mkdir -p target
blood build checkpoint --release --emit cdylib -o target/checkpoint.so
blood build checkpoint --release --emit cdylib --target wasm32-unknown-unknown -o target/becs-checkpoint.wasm
node examples/checkpoint/check.mjs
python3 examples/checkpoint/exchange.py target/checkpoint.so target/becs-checkpoint.wasm
blood build movement --release --emit cdylib --target wasm32-unknown-unknown -o target/becs-web.wasm
node tools/check-web.mjs
blood build movement.wasi.main --release --target wasm32-wasip1 -o target/becs-movement.wasm
result=$(node tools/run-wasi.mjs)
printf '%s\n' "$result"
test "$result" = '1025 768 523755 130805 380211784'
blood build probes.trace.main --release -o target/trace
blood build probes.trace.wasi.main --release --target wasm32-wasip1 -o target/trace.wasm
python3 benchmarks/trace.py --becs target/trace --wasi target/trace.wasm
