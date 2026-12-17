"""Record complete sections before the time check and retry unfinished work in order."""

import argparse
import fcntl
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from sky import canonical, require, sha


def enqueue(root, pending, section, cache):
    section = section.resolve()
    name = section.relative_to(root).as_posix()
    require(
        (section / "samples.json").is_file() and (section / "events.csv").is_file(),
        "Incomplete section",
    )
    key = sha(name.encode())
    ticket = pending / (key + ".json")
    tmp = pending / (key + ".new")
    tmp.write_text(canonical({"section": name, "cache": str(cache.resolve())}))
    tmp.replace(ticket)


def drain(args):
    state = args.state.resolve()
    root = args.followups.resolve()
    require(root.is_dir() and not state.is_relative_to(root), "Invalid location")
    pending = state / "pending"
    pending.mkdir(parents=True, exist_ok=True)
    env = {
        **os.environ,
        "OMP_NUM_THREADS": "1",
        "OPENBLAS_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    with (state / "queue.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for source, cache in args.add:
            enqueue(root, pending, source, cache)
        jobs = [(path, json.loads(path.read_text())) for path in pending.glob("*.json")]
        if not jobs:
            print("No pending sections.")
            return 0
        # Reserve time for returning to the main driver, even on a forced timeout.
        limit = min(args.deadline_epoch - args.reserve_s - 5, int(time.time()) + 420)
        failed = False
        for path, job in sorted(
            jobs, key=lambda p: (p[1]["section"].split("/")[0], p[0].stat().st_mtime_ns)
        ):
            remaining = limit - time.time()
            if remaining < 10:
                print("Out of auxiliary time. Remaining sections stay pending.")
                return 75
            cmd = [
                sys.executable,
                str(Path(__file__).with_name("run.py")),
                "--followups",
                str(root),
                "--section",
                str(root / job["section"]),
                "--cache",
                job["cache"],
                "--state",
                str(state),
                "--deadline-epoch",
                str(limit),
                "--reserve-s",
                "2",
            ]
            try:
                subprocess.run(cmd, check=True, env=env, timeout=remaining)
            except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
                print("Section pending:", job["section"], file=sys.stderr)
                failed = True
                continue
            path.unlink()
        return 75 if failed else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--followups", type=Path, required=True)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument(
        "--add",
        nargs=2,
        type=Path,
        action="append",
        default=[],
        metavar=("SECTION", "CACHE"),
    )
    parser.add_argument("--deadline-epoch", type=int, required=True)
    parser.add_argument("--reserve-s", type=int, required=True)
    args = parser.parse_args()
    require(args.reserve_s >= 0, "Negative reserve")
    os.nice(10)
    sys.exit(drain(args))


if __name__ == "__main__":
    main()
