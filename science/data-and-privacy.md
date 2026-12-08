# Data provenance and privacy

The 3I/ATLAS HDF5 products are hosted by Breakthrough Listen at UC Berkeley.
[The release page](https://seti.berkeley.edu/atlas/) identifies both observing
facilities and source products. [The archive paper](https://doi.org/10.1088/1538-3873/ab3e82)
describes the filterbank format and handling. The
[observation manifest](observations.json) pins the two public downloads used by
this project with SHA-256, observation metadata and attribution. `seti-atlas fetch`
retrieves and verifies them.

This repository publishes software, experiment settings, aggregate metrics and
a sanitized record of distributive validation. Breakthrough Listen provides public
download access. A dataset-specific redistribution license for these two HDF5
files has not been verified. The project keeps the HDF5 originals, repackaged
spectrograms and weights trained on them local. Researchers can rebuild the weights
from the archive inputs. The MIT license applies to the project's software and
documentation.

The research worker processes power spectra and writes frequency, score,
reference-comparison and provenance data. A BOINC server also records operational
data such as host details, account identifiers, network addresses and computation
times. Those are local test records. Exports omit usernames, emails, addresses,
machine names, kernel build identifiers, credentials, signing keys, local paths
and client logs. The supplied server is a loopback-only test instance. Enrolling
public volunteers would require its own privacy notice, data-retention policy and
operational deployment.
