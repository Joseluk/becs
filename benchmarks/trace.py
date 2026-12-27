"""Verify the ordered v1 checkpoint stream against the pre-optimization build."""

import argparse
import hashlib
from pathlib import Path
import subprocess
import sys


# Generated with the same probes.trace client and the a7a36bd core.
EXPECTED_BYTES = 60_753_752
EXPECTED_SHA256 = "2e593a0be5aa6b370ed5b331252bf653642c43f8d134937911c63be8e53c3378"


def verify(program, wasi=False):
    count = 0
    digest = hashlib.sha256()
    path = program.resolve(strict=True)
    if wasi:
        command = ["node", Path(__file__).resolve().parents[1] / "tools/run-wasi.mjs", path]
    else:
        command = [path, "--emit"]
    with subprocess.Popen(command, stdout=subprocess.PIPE) as child:
        for chunk in iter(lambda: child.stdout.read(65536), b""):
            count += len(chunk)
            digest.update(chunk)
        if child.wait() != 0:
            raise ValueError(f"{program} failed with status {child.returncode}")
    if count != EXPECTED_BYTES or digest.hexdigest() != EXPECTED_SHA256:
        raise ValueError(f"Unexpected v1 trace from {program}: {count} bytes, SHA-256 {digest.hexdigest()}")
    print(f"{program.name} matched 384 v1 checkpoints ({count} bytes).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--becs", type=Path, required=True)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--wasi", type=Path, help="check the same trace in a WASI module via Node.js")
    args = parser.parse_args()
    try:
        if args.baseline:
            verify(args.baseline)
        verify(args.becs)
        if args.wasi:
            verify(args.wasi, wasi=True)
    except (OSError, ValueError) as error:
        sys.exit(str(error))
