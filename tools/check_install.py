"""Fetch the committed Blood packages into standalone consumer workspaces."""

import argparse
import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://github.com/Joseluk/becs.git"


def manifest(name, url, revision, parallel):
    def dep(package, capabilities=""):
        return f'''Dep {{
            name: "{package}"
            source: .Git {{ url: "{url}", rev: "{revision}", path: "pkg/{package}" }}
            {capabilities}
        }}'''
    deps = dep("becs")
    if parallel:
        deps += "\n        " + dep("becs_tasks", "caps: [.Scheduler]")
    return f'''Package {{
    name: "{name}"
    src: "."
    deps: [
        {deps}
    ]
    caps: {"[.Scheduler]" if parallel else "[]"}
}}
'''


def verify(url, revision, local, parallel):
    name = "lifecycle" if parallel else "demo"
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", BLOOD_NO_VERDICT_CACHE="1")
    if local:
        # Only the local, read-only fixture needs this opt-in.
        env["BLOOD_PKG_ALLOW_LOCAL"] = "1"
    with tempfile.TemporaryDirectory(dir=ROOT / "target") as tmp:
        folder = Path(tmp)
        app = folder / name
        app.mkdir()
        (folder / "workspace.blood").write_text(f'Workspace {{ members: ["{name}"] }}\n', encoding="utf-8")
        (app / "package.blood").write_text(manifest(name, url, revision, parallel), encoding="utf-8")
        if parallel:
            code = (ROOT / "examples/lifecycle/stage_tests.blood").read_text(encoding="utf-8")
        else:
            body = (ROOT / "README.md").read_text(encoding="utf-8")
            code = body.partition("```blood\n")[2].partition("```")[0]
        (app / "client_tests.blood").write_text(code, encoding="utf-8")
        test = "a consumer runs independent projections" if parallel else "move by one step"
        for args in (["pkg", "lock"], ["check"], ["test", "--release", "-k", test]):
            subprocess.run(["blood", *args], cwd=folder, env=env, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--remote", action="store_true", help="use the public origin instead of the local Git repo")
    args = parser.parse_args()
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    url = ORIGIN if args.remote else ROOT.as_posix()
    (ROOT / "target").mkdir(exist_ok=True)
    for parallel in (False, True):
        print(f"Testing {'pooled' if parallel else 'capability-free'} installation of {revision}", flush=True)
        verify(url, revision, not args.remote, parallel)


if __name__ == "__main__":
    main()
