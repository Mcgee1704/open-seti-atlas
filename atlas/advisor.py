"""Generate bounded assistant proposals from an aggregate-only queue summary."""

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import __version__, pipeline
from .local_ai import LocalAI
from .profile import TASKS

PROMPT = Path(__file__).with_name("prompts") / "field-station-v1.md"
SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["action", "reason"],
    "properties": {"action": {"type": "string", "enum": list(TASKS)},
                   "reason": {"type": "string"}},
}


def context(queue, profile):
    completed, pending = pipeline.queue_status(queue)
    summary = pipeline.summary(completed, pending)
    return {
        "atlas_version": __version__,
        "counts": {key: summary[key]
                   for key in ("complete", "queued", "scored", "flagged", "also_flagged_in_reference")},
        "available": {"pytorch_checkpoints": any(path and path.is_file() for path in (profile.rfi, profile.anomaly)),
                      "pytorch_results": (queue / "ml-results.json").is_file(),
                      "candidate_review": (queue / "review.json").is_file()},
    }


def proposal(value):
    if (not isinstance(value, dict) or set(value) != {"action", "reason"} or value["action"] not in TASKS
            or not isinstance(value["reason"], str) or not 1 <= len(value["reason"].strip()) <= 500
            or any(ord(char) < 32 for char in value["reason"])):
        raise ValueError("Invalid assistant proposal. Expected one known action and a short printable reason.")
    return value


def suggest(queue, profile, provider, model=None):
    data = json.dumps(context(queue, profile))
    instructions = PROMPT.read_text(encoding="utf-8")
    if provider == "local":
        connector = LocalAI(profile.provider, profile.endpoint or None, profile.threads,
                            "cpu" if profile.device == "cpu" else "auto")
        name = model or profile.llm_model
        connector.model_info(name)
        reply = connector.chat(name, [{"role": "system", "content": instructions},
                                      {"role": "user", "content": data}], SCHEMA)
    else:
        reply = external(provider, instructions + "\n\nQueue summary:\n" + data, model)
    return proposal(json.loads(reply))


def external(provider, prompt, model):
    if provider not in ("codex", "gemini"):
        raise ValueError("Choose local, Codex or Gemini.")
    executable = shutil.which(provider)
    if executable is None:
        raise ValueError(f"{provider} CLI is missing. Install and sign in to use this assistant.")
    with tempfile.TemporaryDirectory(prefix="atlas-advisor-") as directory:
        sandbox = Path(directory)
        schema = sandbox / "schema.json"
        answer = sandbox / "answer.json"
        schema.write_text(json.dumps(SCHEMA), encoding="utf-8")
        if provider == "codex":
            command = [executable, "exec", "--ephemeral", "--ignore-user-config", "--ignore-rules",
                       "--skip-git-repo-check", "--sandbox", "read-only", "--disable", "shell_tool",
                       "--disable", "apps", "-c", 'web_search="disabled"', "--output-schema", str(schema), "--output-last-message", str(answer)]
            command += ["--model", model] if model else []
            command.append("-")
        else:
            policy = sandbox / "text-only.toml"
            policy.write_text('[[rule]]\ntoolName = "*"\ndecision = "deny"\npriority = 999\n',
                              encoding="utf-8")
            command = [executable, "--approval-mode", "plan", "--admin-policy", str(policy),
                       "--output-format", "json"]
            command += ["--model", model] if model else []
        try:
            result = subprocess.run(command, input=prompt, text=True, capture_output=True, timeout=100, cwd=sandbox)
        except subprocess.TimeoutExpired as error:
            raise RuntimeError(f"{provider} did not return a proposal within 100 seconds.") from error
        if result.returncode == 41 and provider == "gemini":
            raise RuntimeError("Gemini CLI needs a Google sign-in or a configured API credential.")
        if result.returncode:
            raise RuntimeError(f"{provider} exited with status {result.returncode}. Check the CLI and its sign-in.")
        if provider == "codex":
            return answer.read_text(encoding="utf-8")
        return json.loads(result.stdout)["response"]
