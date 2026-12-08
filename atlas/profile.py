"""Portable local compute settings shared by the GUI and CLI."""

from dataclasses import dataclass, fields
from pathlib import Path

from . import pipeline
from .local_ai import LocalAI
from .review import DEFAULT_MODEL

PATH_FIELDS = frozenset(("model", "rfi", "anomaly", "prompt", "source_dir"))
TASKS = ("status", "run", "score", "review")


@dataclass(frozen=True)
class Profile:
    jobs: int = 1
    threads: int = 2
    batch_size: int = 32
    duty: int = 50
    stride: int = 4
    device: str = "cpu"
    provider: str = "ollama"
    llm_model: str = DEFAULT_MODEL
    endpoint: str = ""
    model: Path | None = None
    rfi: Path | None = None
    anomaly: Path | None = None
    prompt: Path | None = None
    source_dir: Path | None = None

    @classmethod
    def load(cls, path=None):
        return cls.parse(pipeline.read_json(path), path.resolve().parent) if path else cls()

    @classmethod
    def parse(cls, values, directory):
        names = {field.name for field in fields(cls)}
        if not isinstance(values, dict) or values.keys() - names:
            raise ValueError("Invalid compute profile fields.")
        options = dict(values)
        for key in PATH_FIELDS & options.keys():
            value = options[key]
            if value is not None and not isinstance(value, str):
                raise ValueError(f"{key} must be a path or null.")
            options[key] = (directory / Path(value).expanduser()).resolve() if value else None
        profile = cls(**options)
        for key, maximum in (("jobs", 256), ("threads", 256), ("batch_size", 4096), ("duty", 100), ("stride", 32)):
            value = getattr(profile, key)
            if type(value) is not int or not 1 <= value <= maximum:
                raise ValueError(f"{key} must be an integer between 1 and {maximum}.")
        if profile.device not in ("cpu", "auto", "cuda"):
            raise ValueError("Choose CPU, CUDA or automatic device selection.")
        if profile.provider not in ("ollama", "openai-compatible"):
            raise ValueError("Choose Ollama or a local OpenAI-compatible provider.")
        if not isinstance(profile.llm_model, str) or not profile.llm_model.strip():
            raise ValueError("Set the name of the local AI model.")
        if not isinstance(profile.endpoint, str):
            raise ValueError("The LLM endpoint must be a loopback URL.")
        LocalAI(profile.provider, profile.endpoint or None)
        return profile

    def to_json(self):
        return {field.name: str(value) if isinstance(value, Path) else value
                for field in fields(self) for value in (getattr(self, field.name),)}

    def command(self, task, queue):
        if task == "status":
            return ["status", str(queue)]
        if task == "run":
            return ["run", str(queue), "--jobs", str(self.jobs), "--duty", str(self.duty)]
        if task == "score":
            checkpoints = {key: getattr(self, key) for key in ("rfi", "anomaly") if getattr(self, key)}
            if not checkpoints:
                raise ValueError("Select an RFI CNN or autoencoder checkpoint in the compute profile.")
            command = ["ml-score", str(queue), "--output", str(queue / "ml-results.json"),
                       "--threads", str(self.threads), "--device", self.device, "--batch-size", str(self.batch_size),
                       "--duty", str(self.duty), "--stride", str(self.stride)]
            for key, value in checkpoints.items():
                command += [f"--{key}", str(value)]
            return command
        if task != "review":
            raise ValueError("Unknown workflow task.")
        command = ["review", str(queue), "--provider", self.provider, "--model", self.llm_model,
                   "--llm-threads", str(self.threads), "--llm-device", "cpu" if self.device == "cpu" else "auto"]
        for key, value in (("endpoint", self.endpoint), ("prompt", self.prompt), ("source-dir", self.source_dir)):
            if value:
                command += [f"--{key}", str(value)]
        manifest = pipeline.read_json(queue / "manifest.json")
        units = manifest.get("units", [])
        sources = units[0].get("sources", {}) if units else {}
        if tuple(sources.get(key, {}).get("sha256") for key in ("on", "off")) == pipeline.PILOT_SHA256:
            command.append("--pilot-controls")
        return command
