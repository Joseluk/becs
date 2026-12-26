"""Check byte-for-byte checkpoint exchange across a native and a freestanding host."""

import argparse
import ctypes as c
from pathlib import Path
import subprocess
import sys


CAPACITY = 262144
BUFFER = c.c_uint8 * CAPACITY


def native(lib, frame):
    out = BUFFER()
    if frame:
        source = (c.c_uint8 * len(frame)).from_buffer_copy(frame)
        n = lib.becs_checkpoint_step(source, len(frame), out, CAPACITY)
    else:
        n = lib.becs_checkpoint_seed(out, CAPACITY)
    if n > CAPACITY or lib.blood_last_trap_code() != 0:
        raise ValueError("Invalid native output length or runtime trap")
    return bytes(out[:n])


def wasm(module, frame):
    runner = Path(__file__).with_name("bridge.mjs")
    return subprocess.check_output(["node", runner, module], input=frame)


def verify(lib, module):
    left = native(lib, b"")
    right = wasm(module, b"")
    if not left or left != right:
        raise ValueError("Native and WebAssembly seeds differ")
    for bad in (left[:-1], left[1:], left + b"\0"):
        if native(lib, bad) or wasm(module, bad):
            raise ValueError("Unexpected acceptance of a malformed frame")
    for step in range(1, 9):
        # Exchange hosts each time. The next step always sees the bytes
        # emitted by the other implementation.
        old = left
        left, right = native(lib, right), wasm(module, left)
        if not left or left != right or left == old:
            raise ValueError(f"Different or stationary image at step {step}")
    print(f"8 exchanged steps on 1025 records. All {len(left)} bytes agree at each step.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native", type=Path)
    parser.add_argument("wasm", type=Path)
    args = parser.parse_args()
    lib = c.CDLL(str(args.native.resolve(strict=True)))
    buf = [c.POINTER(c.c_uint8), c.c_size_t]
    lib.becs_checkpoint_seed.argtypes = buf
    lib.becs_checkpoint_seed.restype = c.c_uint32
    lib.becs_checkpoint_step.argtypes = buf + buf
    lib.becs_checkpoint_step.restype = c.c_uint32
    lib.blood_thread_leave.restype = None
    lib.blood_thread_enter()
    try:
        verify(lib, args.wasm)
    finally:
        lib.blood_thread_leave()


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
