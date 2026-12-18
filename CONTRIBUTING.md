# Contributing

Open SETI Atlas is open to anyone interested in radio astronomy. You can
contribute a single independent check, ask a question or improve a method.
Use GitHub issues to discuss observations and pull requests to share code
and reproducible reports.

## Recheck an open case

1. Pick an unresolved observation in the [discovery register](science/discovery/README.md).
   Search GitHub issues for its candidate ID. Join the existing discussion
   or open an issue describing the question you want to test.
2. Reproduce the original result on the same data. Then test one change,
   such as a different way to check for interference in the reference scans.
3. Post both results under the same ID. Include the data source, file checksum,
   code version, command and uncertainties. Explain whether the difference
   could change the interpretation. Agreement and inconclusive results are
   useful too.
4. Invite another contributor to repeat the check. A reproducible discrepancy
   can justify a follow-up question even when its cause is still open.

## Start with a work unit

Start with the [volunteer computing guide](VOLUNTEER.md) to reproduce an analysis.

Anyone can use an AI assistant to investigate an observation or improve a method.
For a first contribution, pick a work unit from the volunteer guide. Ask your
assistant to compare the same frequency range in the target and reference scans
and report where a flagged feature appears. Open a GitHub issue with the archive
link, file digest, frequency range, command and a compact result so another
person can check it. Link large telescope files at their source archive.

## Propose a method change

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

## Credit sources and share findings

When a result depends on an external dataset, skill or example, cite the
original team and the revision used. Link the experiment to its entry in
[Data and skill credits](RESEARCH-CREDITS.md) and link back from that entry.
Record exactly what was tested and what remains uncertain. Include negative
results and [check existing discussions](RESEARCH-CREDITS.md#share-a-new-finding)
before proposing a new issue or change. Use public project channels for
reproducible findings and keep private materials local.
