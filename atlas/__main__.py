"""Command-line entry point for the coordinator and workers."""

import argparse
import json
import os
import subprocess
import sys
from contextlib import nullcontext
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from . import RELEASE_NAME, __version__, pipeline
from .review import DEFAULT_MODEL
from .compute import ComputeBudget, queue_operation
from .profile import Profile, TASKS

DEMO = Path("work/demo")


def run(queue, jobs, limit, duty=100):
    with queue_operation(queue, "run"):
        completed, pending = pipeline.queue_status(queue)
        selected = pending[:limit]
        if jobs == 1:
            for index, entry in enumerate(selected, 1):
                name = pipeline.run_job(queue, entry, duty)
                print(f"Completed {index}/{len(selected)}: {name}", flush=True)
        elif selected:
            with ProcessPoolExecutor(max_workers=min(jobs, len(selected))) as executor:
                futures = [executor.submit(pipeline.run_job, queue, entry, duty) for entry in selected]
                for index, future in enumerate(as_completed(futures), 1):
                    print(f"Completed {index}/{len(selected)}: {future.result()}", flush=True)
        completed, pending = pipeline.queue_status(queue)
        report = pipeline.summary(completed, pending)
        pipeline.write_json(queue / "summary.json", report)
        print(f'{report["complete"]} complete · {report["queued"]} queued · {report["flagged"]} flagged channels', flush=True)


def positive(value):
    count = int(value)
    if count < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return count


def duty_percent(value):
    count = positive(value)
    if count > 100:
        raise argparse.ArgumentTypeError("must be between 1 and 100")
    return count


def compute_options(parser):
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="cpu")
    parser.add_argument("--threads", type=positive, default=2, help="PyTorch CPU threads")
    parser.add_argument("--batch-size", type=positive, default=32, help="Number of patches per batch")
    parser.add_argument("--duty", type=duty_percent, default=50, help="Compute duty target from 1 to 100 percent")


def main():
    parser = argparse.ArgumentParser(prog="seti-atlas", description="SETI Atlas · 3I/ATLAS volunteer-computing prototype")
    parser.add_argument("--version", action="version", version=f"SETI Atlas {__version__} · {RELEASE_NAME}")
    commands = parser.add_subparsers(dest="command", required=True)

    fetch = commands.add_parser("fetch", help="Download the paired public Green Bank observations")
    fetch.add_argument("--controls", action="store_true", help="Also download the two pinned OFF comparison scans")
    fetch.add_argument("directory", type=Path, nargs="?", default=DEMO / "source")
    prepare = commands.add_parser("prepare", help="Partition a paired HDF5 observation")
    prepare.add_argument("--on", type=Path, required=True)
    prepare.add_argument("--off", type=Path, required=True)
    prepare.add_argument("--queue", type=Path, required=True)
    prepare.add_argument("--channels", type=positive, default=2048)
    prepare.add_argument("--model", type=Path, help="Local trained neural model JSON")

    train = commands.add_parser("train", help="Train a small neural model on local reference data")
    train.add_argument("--reference", type=Path, required=True)
    train.add_argument("--output", type=Path, required=True)

    demo = commands.add_parser("demo", help="Download, prepare and analyze the public pilot")
    demo.add_argument("--directory", type=Path, default=DEMO)
    demo.add_argument("--jobs", type=positive, default=1)
    demo.add_argument("--duty", type=duty_percent, default=100)
    demo.add_argument("--model", type=Path, help="Use this neural model and a separate queue for its weights")

    queue_run = commands.add_parser("run", help="Process or resume a local queue")
    queue_run.add_argument("queue", type=Path)
    queue_run.add_argument("--jobs", type=positive, default=1)
    queue_run.add_argument("--duty", type=duty_percent, default=100, help="Compute duty target per worker")
    queue_run.add_argument("--limit", type=positive, help="Process at most this many pending packages")

    review = commands.add_parser("review", help="Review flagged candidates using a local Ollama model")
    review.add_argument("queue", type=Path)
    review.add_argument("--source-dir", type=Path, help="Original HDF5 directory (default: source beside the queue)")
    review.add_argument("--control", type=Path, action="append", default=[], help="Additional off-target HDF5 scan; repeat to add more")
    review.add_argument("--pilot-controls", action="store_true", help="Use the two extra pinned 3I/ATLAS off-target scans")
    review.add_argument("--model", default=DEFAULT_MODEL, help="Model available on the local server")
    review.add_argument("--provider", choices=("ollama", "openai-compatible"), default="ollama")
    review.add_argument("--endpoint", help="Loopback server origin, including its port")
    review.add_argument("--prompt", type=Path, help="Local alternate candidate-review prompt Markdown")
    review.add_argument("--llm-threads", type=positive, default=2, help="Ollama CPU threads per request")
    review.add_argument("--llm-device", choices=("cpu", "auto"), default="cpu", help="Ollama placement")

    background = commands.add_parser("ml-background", help="Extract unlabeled off-target PyTorch patches")
    background.add_argument("queue", type=Path)
    background.add_argument("output", type=Path)
    background.add_argument("--split", choices=("train", "validation"), required=True)
    background.add_argument("--stride", type=positive, default=16)

    ml_train = commands.add_parser("ml-train", help="Fit an RFI CNN or background autoencoder")
    ml_train.add_argument("kind", choices=("rfi", "anomaly"))
    ml_train.add_argument("--train", type=Path, required=True)
    ml_train.add_argument("--validation", type=Path, required=True)
    ml_train.add_argument("--output", type=Path, required=True)
    ml_train.add_argument("--provenance", choices=("synthetic", "observational"), required=True)
    ml_train.add_argument("--epochs", type=positive, default=8)
    compute_options(ml_train)

    ml_score = commands.add_parser("ml-score", help="Score an Atlas package or queue on CPU or CUDA")
    ml_score.add_argument("input", type=Path, help="Atlas NPZ package or queue directory")
    ml_score.add_argument("--output", type=Path, required=True)
    ml_score.add_argument("--rfi", type=Path)
    ml_score.add_argument("--anomaly", type=Path)
    compute_options(ml_score)
    ml_score.add_argument("--stride", type=positive, default=1)

    index = commands.add_parser("archive-import", help="Index observation candidates from CSV")
    index.add_argument("database", type=Path)
    index.add_argument("csv", type=Path)

    match = commands.add_parser("archive-match", help="Find independent recurrences for an archived candidate")
    match.add_argument("database", type=Path)
    match.add_argument("candidate")
    match.add_argument("--radius-deg", type=float, required=True)
    match.add_argument("--tolerance-hz", type=float, required=True)
    match.add_argument("--min-gap-days", type=float, default=1 / 24)
    match.add_argument("--window-days", type=float, required=True)
    match.add_argument("--output", type=Path)

    worker = commands.add_parser("worker", help="Analyze one self-contained package")
    worker.add_argument("input", type=Path)
    worker.add_argument("output", type=Path)

    status = commands.add_parser("status", help="Summarize current progress as JSON")
    status.add_argument("queue", type=Path)

    gui = commands.add_parser("gui", help="Open the native Linux dashboard")
    gui.add_argument("--directory", type=Path, default=DEMO, help="Pilot download and queue directory")
    display_source = gui.add_mutually_exclusive_group()
    display_source.add_argument("--queue", type=Path, help="Open an existing custom queue")
    display_source.add_argument("--model", type=Path, help="Use a local neural model for the pilot")

    gui.add_argument("--profile", type=Path, help="Local compute profile JSON")

    workflow = commands.add_parser("workflow", help="Run a validated action using a local compute profile")
    workflow.add_argument("queue", type=Path)
    action = workflow.add_mutually_exclusive_group(required=True)
    action.add_argument("--task", choices=TASKS)
    action.add_argument("--apply", type=Path, help="Explicitly apply a validated assistant proposal JSON")
    workflow.add_argument("--profile", type=Path)

    assist = commands.add_parser("assist", help="Export an aggregate summary or ask for an action proposal")
    assist.add_argument("queue", type=Path)
    assist.add_argument("--provider", choices=("export", "local", "codex", "gemini"), default="export")
    assist.add_argument("--profile", type=Path)
    assist.add_argument("--model")
    assist.add_argument("--output", type=Path)

    idle = commands.add_parser("idle", help="Run a local task when the Linux screen saver is active")
    idle.add_argument("queue", type=Path, nargs="?")
    idle.add_argument("--probe", action="store_true", help="Check support without starting a worker")
    idle.add_argument("--task", choices=("run", "score", "review"), default="run")
    idle.add_argument("--profile", type=Path)
    idle.add_argument("--interval", type=positive, default=3, help="Poll every N seconds")

    args = parser.parse_args()
    try:
        if args.command == "fetch":
            pipeline.fetch(args.directory, print)
            if args.controls:
                from .review import fetch_controls

                on, off = ({"sha256": checksum} for checksum in pipeline.PILOT_SHA256)
                fetch_controls(args.directory, on, off, print)
        elif args.command == "prepare":
            model = pipeline.read_json(args.model) if args.model else None
            pipeline.prepare(args.on, args.off, args.queue, args.channels, print, model)
        elif args.command == "train":
            pipeline.train_neural(args.reference, args.output, print)
        elif args.command == "run":
            run(args.queue, args.jobs, args.limit, args.duty)
        elif args.command == "worker":
            print(pipeline.analyze(args.input, args.output))
        elif args.command == "review":
            from .review import review as review_candidates
            from .local_ai import LocalAI
            directory = args.source_dir or args.queue.parent / "source"
            connector = LocalAI(args.provider, args.endpoint, args.llm_threads, args.llm_device)
            with queue_operation(args.queue, "review"):
                result = review_candidates(args.queue, directory, args.control, args.pilot_controls, args.model,
                                           lambda message: print(message, flush=True), connector, args.prompt)
            counts = " · ".join(f"{count} {label}" for label, count in sorted(result["counts"].items()))
            print(f'Review report: {args.queue / "review.json"} ({counts or "no candidates"})')
            if any(not item["model_output_valid"] for item in result["candidates"]):
                print("Some model responses failed validation. Those candidates remain unresolved.", file=sys.stderr)
        elif args.command == "ml-background":
            from .ml import extract_background
            extract_background(args.queue, args.output, args.split, args.stride)
            print(args.output)
        elif args.command == "ml-train":
            from .ml import train as train_ml
            print(json.dumps(train_ml(args.kind, args.train, args.validation, args.output,
                                      args.device, args.epochs, args.provenance,
                                      ComputeBudget(args.threads, args.batch_size, args.duty)), indent=2))
        elif args.command == "ml-score":
            from .ml import infer
            checkpoints = {name: path for name, path in (("rfi", args.rfi), ("anomaly", args.anomaly)) if path}
            if not checkpoints:
                parser.error("ml-score needs --rfi, --anomaly, or both")
            operation = queue_operation(args.input, "score") if args.input.is_dir() else nullcontext()
            with operation:
                result = infer(args.input, args.output, checkpoints, args.device, args.stride,
                               ComputeBudget(args.threads, args.batch_size, args.duty))
            print(f'{len(result["units"])} units scored on {result["device"]}: {args.output}')
        elif args.command in ("archive-import", "archive-match"):
            import sqlite3
            from . import archive
            try:
                if args.command == "archive-import":
                    result = archive.ingest(args.database, args.csv)
                else:
                    result = archive.correlate(args.database, args.candidate, args.radius_deg,
                                               args.tolerance_hz, args.min_gap_days, args.window_days)
                    if args.output:
                        pipeline.write_json(args.output, result)
            except sqlite3.Error as error:
                raise RuntimeError(f"Archive error: {error}") from error
            print(json.dumps(result, indent=2))
        elif args.command == "status":
            print(json.dumps(pipeline.summary(*pipeline.queue_status(args.queue)), indent=2))
        elif args.command == "demo":
            model = pipeline.read_json(args.model) if args.model else None
            queue = pipeline.demo_queue(args.directory, args.model)
            if not (queue / "manifest.json").exists():
                on, off = pipeline.fetch(args.directory / "source", lambda msg: print(msg, flush=True))
                pipeline.prepare(on, off, queue, 2048, lambda msg: print(msg, flush=True), model)
            run(queue, args.jobs, None, args.duty)
        elif args.command == "gui":
            from .desktop import launch
            launch(args.directory, args.queue, args.model, args.profile)
        elif args.command == "workflow":
            from .advisor import proposal

            profile = Profile.load(args.profile)
            task = proposal(pipeline.read_json(args.apply))["action"] if args.apply else args.task
            thread_limit = str(profile.threads)
            env = dict(os.environ, OPENBLAS_NUM_THREADS=thread_limit, OMP_NUM_THREADS=thread_limit,
                       MKL_NUM_THREADS=thread_limit)
            return subprocess.call([sys.executable, "-m", "atlas", *profile.command(task, args.queue.resolve())], env=env)
        elif args.command == "idle":
            from .idle import locate, run as run_when_idle

            if args.probe:
                service, _, active = locate()
                print(json.dumps({"service": service, "active": active}))
            else:
                if args.queue is None:
                    parser.error("idle requires a queue unless --probe is used.")
                profile = Profile.load(args.profile)
                run_when_idle(profile.command(args.task, args.queue.resolve()), profile.threads, args.interval)
        elif args.command == "assist":
            from .advisor import context, suggest

            profile = Profile.load(args.profile)
            result = (context(args.queue, profile) if args.provider == "export"
                      else suggest(args.queue, profile, args.provider, args.model))
            if args.output:
                pipeline.write_json(args.output, result)
            print(json.dumps(result, indent=2))
    except KeyboardInterrupt:
        return 130
    except (OSError, ValueError, KeyError, RuntimeError, ImportError) as error:
        print(f"SETI Atlas: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
