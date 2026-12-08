"""Command-line entry point for the coordinator and workers."""

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from . import RELEASE_NAME, __version__, pipeline
from .review import DEFAULT_MODEL

DEMO = Path("work/demo")


def run(queue, jobs, limit):
    completed, pending = pipeline.queue_status(queue)
    selected = pending[:limit]
    if jobs == 1:
        for index, entry in enumerate(selected, 1):
            name = pipeline.run_job(queue, entry)
            print(f"Completed {index}/{len(selected)}: {name}", flush=True)
    elif selected:
        with ProcessPoolExecutor(max_workers=min(jobs, len(selected))) as executor:
            futures = [executor.submit(pipeline.run_job, queue, entry) for entry in selected]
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


def main():
    parser = argparse.ArgumentParser(prog="seti-atlas", description="SETI Atlas · 3I/ATLAS volunteer-computing prototype")
    parser.add_argument("--version", action="version", version=f"SETI Atlas {__version__} · {RELEASE_NAME}")
    commands = parser.add_subparsers(dest="command", required=True)

    fetch = commands.add_parser("fetch", help="Download the paired public Green Bank observations")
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
    demo.add_argument("--model", type=Path, help="Use this neural model and a separate queue for its weights")

    queue_run = commands.add_parser("run", help="Process or resume a local queue")
    queue_run.add_argument("queue", type=Path)
    queue_run.add_argument("--jobs", type=positive, default=1)
    queue_run.add_argument("--limit", type=positive, help="Process at most this many pending packages")

    review = commands.add_parser("review", help="Review flagged candidates using a local Ollama model")
    review.add_argument("queue", type=Path)
    review.add_argument("--source-dir", type=Path, help="Original HDF5 directory (default: source beside the queue)")
    review.add_argument("--control", type=Path, action="append", default=[], help="Additional off-target HDF5 scan; repeat to add more")
    review.add_argument("--pilot-controls", action="store_true", help="Use the two extra pinned 3I/ATLAS off-target scans")
    review.add_argument("--model", default=DEFAULT_MODEL, help="Installed local Ollama model")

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

    args = parser.parse_args()
    try:
        if args.command == "fetch":
            pipeline.fetch(args.directory, print)
        elif args.command == "prepare":
            model = pipeline.read_json(args.model) if args.model else None
            pipeline.prepare(args.on, args.off, args.queue, args.channels, print, model)
        elif args.command == "train":
            pipeline.train_neural(args.reference, args.output, print)
        elif args.command == "run":
            run(args.queue, args.jobs, args.limit)
        elif args.command == "worker":
            print(pipeline.analyze(args.input, args.output))
        elif args.command == "review":
            from .review import review as review_candidates
            directory = args.source_dir or args.queue.parent / "source"
            result = review_candidates(args.queue, directory, args.control, args.pilot_controls, args.model,
                                       lambda message: print(message, flush=True))
            counts = " · ".join(f"{count} {label}" for label, count in sorted(result["counts"].items()))
            print(f'Review report: {args.queue / "review.json"} ({counts or "no candidates"})')
            if any(not item["model_output_valid"] for item in result["candidates"]):
                print("Some model responses failed validation. Those candidates remain unresolved.", file=sys.stderr)
        elif args.command == "status":
            print(json.dumps(pipeline.summary(*pipeline.queue_status(args.queue)), indent=2))
        elif args.command == "demo":
            model = pipeline.read_json(args.model) if args.model else None
            queue = pipeline.demo_queue(args.directory, args.model)
            if not (queue / "manifest.json").exists():
                on, off = pipeline.fetch(args.directory / "source", lambda msg: print(msg, flush=True))
                pipeline.prepare(on, off, queue, 2048, lambda msg: print(msg, flush=True), model)
            run(queue, args.jobs, None)
        elif args.command == "gui":
            from .desktop import launch
            launch(args.directory, args.queue, args.model)
    except KeyboardInterrupt:
        return 130
    except (OSError, ValueError, KeyError, RuntimeError, ImportError) as error:
        print(f"SETI Atlas: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
