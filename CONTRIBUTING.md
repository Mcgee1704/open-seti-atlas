# Contributing

Open SETI Atlas develops reproducible radio candidate ranking and distributed
execution. Issues and pull requests are welcome.
Start with the [volunteer computing guide](VOLUNTEER.md) to reproduce an analysis.

Anyone can use an AI assistant to investigate an observation or improve a method.
For a first contribution, pick a work unit from the volunteer guide. Ask your
assistant to compare the same frequency range in the target and reference scans
and report where a flagged feature appears. Open a GitHub issue with the archive
link, file digest, frequency range, command and a compact result so another
person can check it. Link large telescope files at their source archive.

If you propose a change to the ranking, run the original and modified methods on
the same inputs and include both results in your pull request.

For a method change, state the input files and digests, calibration and evaluation
splits, injection range, model revision, and the results for both controls and
injected signals. Include a plain command to reproduce the experiment. Keep tests
against independent days, telescopes or observing cadences separate from tests
against held-out channels of the same observation.

For a BOINC change, include the app version and a sanitized report showing the input
digest, confirmation from distinct hosts, and the server's validation decision.
See [data and privacy](science/data-and-privacy.md) before uploading artifacts.

## AI-2027 Edition contributions

Start from the [candidate-review master prompt](atlas/prompts/candidate-review-v1.md)
and [model card template](science/model-card-template.md). The CLI accepts local
prompt variants via `review --prompt`; the result schema and evidence checks still
apply. Another implementation can also provide an Ollama or local
OpenAI-compatible model endpoint, or a separately trained Atlas PyTorch
checkpoint for `ml-score`.

Submit a pull request with the model card and reproducible evidence. The
maintainer checks the diff, licensing and provenance, and tries the reproduction
against held-out examples before considering integration. CI checks public
fixtures without credentials. A model's claims about signal origin still need
scientific review. Maintainers can inspect pending submissions with
`gh pr list --state open`.
