"""Run the movement smoke test through the generated C ABI on a desktop host."""

import ctypes
from pathlib import Path
import sys


def main():
    library = ctypes.CDLL(str(Path(sys.argv[1]).resolve(strict=True)))
    run = library.becs_motion_squared
    run.argtypes = [ctypes.c_uint32, ctypes.c_uint32]
    run.restype = ctypes.c_int64
    library.blood_thread_leave.restype = None
    library.blood_thread_enter()
    try:
        cases = [(0, 1, -1), (1, 0, -1), (1, 1, 0), (5, 2, 116),
                 (1025, 7, 380211784), (100000, 120, 52075383449)]
        for n, ticks, expected in cases:
            value = run(n, ticks)
            trap = library.blood_last_trap_code()
            if trap or value != expected:
                sys.exit(f"Input {n} {ticks} gave {value}, trap {trap}, expected {expected}")
        print("Native movement results match with no runtime traps.")
    finally:
        library.blood_thread_leave()


if __name__ == "__main__":
    main()
