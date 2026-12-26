"""Build the workload clients with the pins and toolchains of benchmarks/reference."""

import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys


HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parent / "reference"
TARGET = HERE / "target"
EXE = ".exe" if os.name == "nt" else ""
PROGRAMS = {
    "flecs": TARGET / ("flecs-workloads" + EXE),
    "entt": TARGET / ("entt-workloads" + EXE),
    "bevy": TARGET / "release" / ("bevy-workloads" + EXE),
}


def build(name):
    # Load this checkout's file in a fresh namespace. Both runners are named run.py.
    spec = importlib.util.spec_from_file_location("movement_reference", REFERENCE / "run.py")
    ref = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ref)
    TARGET.mkdir(exist_ok=True)
    ref.TARGET, ref.PROGRAMS = TARGET, PROGRAMS
    if name == "bevy":
        # Retain the package identity and exact lockfile, changing just the bin target.
        manifest = (REFERENCE / "Cargo.toml").read_text(encoding="utf-8")
        package, binary = manifest.split("[[bin]]")
        binary = binary.replace("bevy-movement", "bevy-workloads").replace("movement.rs", "../workloads.rs")
        (TARGET / "Cargo.toml").write_text(package + "[[bin]]" + binary, encoding="utf-8")
        shutil.copyfile(REFERENCE / "Cargo.lock", TARGET / "Cargo.lock")
        ref.HERE = TARGET
        ref.build(name)
    else:
        cmd = ref.native_command(name)  # checks the upstream hashes even on cache hits
        ext = "c" if name == "flecs" else "cpp"
        cmd[cmd.index(REFERENCE / f"movement.{ext}")] = HERE / f"workloads.{ext}"
        if name == "flecs":  # sparse fields and the excluded term need query plans
            cmd.insert(1, ("/D" if os.name == "nt" else "-D") + "FLECS_QUERY_PLANS")
        env = dict(os.environ, TMP=str(TARGET), TEMP=str(TARGET), TMPDIR=str(TARGET))
        subprocess.run(cmd, check=True, cwd=TARGET, env=env, stdout=sys.stderr)
