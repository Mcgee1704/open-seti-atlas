# Contributing

Open SETI Atlas develops reproducible radio candidate ranking and distributed
execution. Issues and pull requests are welcome.

For a method change, state the input files and digests, calibration and evaluation
splits, injection range, model revision, and the results for both controls and
injected signals. Include a plain command to reproduce the experiment. Keep tests
against independent days, telescopes or observing cadences separate from tests
against held-out channels of the same observation.

For a BOINC change, include the app version and a sanitized report showing the input
digest, confirmation from distinct hosts, and the server's validation decision.
See [data and privacy](science/data-and-privacy.md) before uploading artifacts.
