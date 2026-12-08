# Second-stage candidate review

Second Look analyzes the completed first-stage flags on the local coordinator.
For the 3I/ATLAS pilot the target is scan 0013; comparison scans are 0014,
0016 and 0018, using Green Bank bank `blc21` of the intermediate-resolution
HDF5 product. The latter two files are optional and are fetched with pinned
checksums by `review --pilot-controls`. The report records their file names,
source URLs, digests, start times and pointing coordinates.

At each candidate's exact frequency bin, the review compares its log power
with local background bins 3–16 channels away on either side. Each integration
has its own median and MAD-derived noise scale with a small numerical floor.
At least 80% of integrations and a minimum of 12 must be usable. The pilot calls
an exact-bin excess persistent when it exceeds six robust contrast units in
at least 60% of usable integrations. These are exploratory rules. The contrast
is a local statistic with no calibrated false-alarm probability.

A local Ollama model reviews groups of candidates that share the same pattern
of measured off-target matches and first-stage comparison flags. It sees
representative frequencies, measurements and curated source summaries.
It labels possible interference, likely interference or instrument response,
or unresolved. A likely label requires persistent excess in multiple
off-target scans. A shared first-stage flag alone can support a possible label.
A conflicting model response leaves the group unresolved. The JSON retains
the independent measurements, model digest, review labels, and evidence IDs.

The second stage uses the idea of comparing candidate frequencies with
off-target observations described in the [original Green Bank study](https://doi.org/10.3847/2515-5172/ae3083).
The [Berkeley data release](https://seti.berkeley.edu/atlas/) provides the
observation files and cadence context. That study used higher-resolution data.
Its findings do not identify the origin of individual candidates in this
coarse-resolution review. Shared excess can arise from interference or the
instrument. An unresolved label leaves the origin open.

The local process sends structured numerical evidence and curated citations
to the Ollama loopback API. It does not hand raw samples, logs or credentials
to a model provider. A source paper's conclusions are context and cannot
supply an off-target recurrence measurement.
