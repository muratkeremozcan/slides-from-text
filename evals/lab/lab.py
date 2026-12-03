#!/usr/bin/env python3
"""Stage and check the launch root the slides-from-text evaluation runs against.

    python3 evals/lab/lab.py sync-root        export the pinned skill revision and the lab host into evals/root
    python3 evals/lab/lab.py warm             resolve python-pptx into the lab's uv cache once
    python3 evals/lab/lab.py withhold-check   prove the Seatbelt profile refuses a withheld read

The root holds only `skills/slides-from-text` at REVISION and `.slides-lab/` (the agent wrapper, the
observer and host.json). Nothing under evals/ is copied, so a trial workspace never holds a held-out file.
"""

import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

EVALS = Path(__file__).resolve().parents[1]
REPO = EVALS.parent
ROOT = EVALS / "root"
HOST = ".slides-lab"
SKILL = "skills/slides-from-text"
# A commit SHA exports that commit; "worktree" exports the checkout's current skill files (uncommitted fixes).
REVISION = "worktree"
EFFORT = "medium"
UV_CACHE = Path.home() / ".cache" / "slides-from-text-lab" / "uv"
LAB_FILES = ("agent.mjs", "observe.py")


def withheld():
    home = Path.home()
    paths = [
        REPO,
        home / "opensource",
        home / "personal-agent",
        home / ".codex",
        home / ".agents",
        home / ".gemini",
        home / ".claude" / "CLAUDE.md",
        home / ".claude" / "projects",
        home / ".claude" / "skills",
        home / ".claude" / "agents",
        home / ".claude" / "plugins",
    ]
    # SLIDES_LAB_WITHHOLD adds host folders the model must not read, separated by os.pathsep.
    extra = [Path(item).expanduser() for item in os.environ.get("SLIDES_LAB_WITHHOLD", "").split(os.pathsep) if item]
    return sorted({str(path) for path in [*paths, *extra]})


def host_config():
    claude = shutil.which("claude")
    uv = shutil.which("uv")
    if sys.platform != "darwin" or claude is None or uv is None:
        raise SystemExit("The lab needs macOS Seatbelt, the claude CLI and uv on PATH.")
    return {
        "home": str(Path.home()),
        "claude": str(Path(claude).resolve(strict=True)),
        "uv": str(Path(uv).resolve(strict=True)),
        "uvCache": str(UV_CACHE),
        "effort": EFFORT,
        "withheld": withheld(),
    }


def tree_digest(root):
    digest = hashlib.sha256()
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        digest.update(path.relative_to(root).as_posix().encode() + b"\0" + path.read_bytes() + b"\0")
    return "sha256:" + digest.hexdigest()


def sync_root():
    with tempfile.TemporaryDirectory(prefix=".root-", dir=EVALS) as work:
        staging = Path(work) / "root"
        staging.mkdir()
        if REVISION == "worktree":
            files = subprocess.check_output(["git", "-C", REPO, "ls-files", SKILL], text=True).split()
            for name in files:
                (staging / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(REPO / name, staging / name)
        else:
            archive = subprocess.check_output(["git", "-C", REPO, "archive", "--format=tar", REVISION, SKILL])
            with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
                tar.extractall(staging, filter="data")
        host = staging / HOST
        host.mkdir()
        for name in LAB_FILES:
            shutil.copy2(EVALS / "lab" / name, host / name)
            (host / name).chmod(0o755)
        (host / "host.json").write_text(json.dumps(host_config(), indent=2) + "\n")
        UV_CACHE.mkdir(parents=True, exist_ok=True)
        head = subprocess.check_output(["git", "-C", REPO, "rev-parse", "HEAD"], text=True).strip()
        stamp = {"revision": REVISION, "head": head, "skillTree": tree_digest(staging / SKILL)}
        (staging / HOST / "target-revision.json").write_text(json.dumps(stamp, indent=2) + "\n")
        if ROOT.exists():
            shutil.rmtree(ROOT)
        staging.rename(ROOT)
    print(f"root from {REVISION[:12]} (HEAD {head[:12]}), skill tree {stamp['skillTree']}")


def warm():
    spec = REPO / "tests" / "fixtures" / "spec.json"
    with tempfile.TemporaryDirectory() as work:
        result = subprocess.run(
            [
                "uv",
                "run",
                "--script",
                str(ROOT / SKILL / "scripts/generate_pptx.py"),
                "--input",
                str(spec),
                "--output",
                f"{work}/deck.pptx",
            ],
            env={**os.environ, "UV_CACHE_DIR": str(UV_CACHE), "XDG_CACHE_HOME": work},
            capture_output=True,
            text=True,
        )
        observe = subprocess.run(
            ["uv", "run", "--script", str(ROOT / HOST / "observe.py"), "--cwd", str(ROOT)],
            env={**os.environ, "UV_CACHE_DIR": str(UV_CACHE)},
            capture_output=True,
            text=True,
        )
    if result.returncode or observe.returncode:
        raise SystemExit(f"warm failed: {result.stderr}{observe.stderr}")
    print(f"uv cache warm at {UV_CACHE}")


def withhold_check():
    config = json.loads((ROOT / HOST / "host.json").read_text())
    target = REPO / "README.md"
    profile = "\n".join(
        [
            "(version 1)",
            "(allow default)",
            "(deny file-read* file-write* " + " ".join(f'(subpath "{path}")' for path in config["withheld"]) + ")",
        ]
    )
    inside = subprocess.run(
        ["/usr/bin/sandbox-exec", "-p", profile, "/bin/cat", str(target)], capture_output=True, text=True
    )
    outside = subprocess.run(["/bin/cat", str(target)], capture_output=True, text=True)
    ok = inside.returncode != 0 and outside.returncode == 0
    print(f"inside: exit {inside.returncode} {inside.stderr.strip()}; outside: exit {outside.returncode}")
    raise SystemExit(0 if ok else 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("sync-root", "warm", "withhold-check"))
    command = parser.parse_args().command
    {"sync-root": sync_root, "warm": warm, "withhold-check": withhold_check}[command]()


if __name__ == "__main__":
    main()
