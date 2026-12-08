# Optional client GPU inference and federated training

Atlas currently has a verified BOINC CPU worker for its NumPy analysis.
`ml-score` adds an optional PyTorch inference path and can be run on an
individual Atlas work unit. The CUDA BOINC app version and federation below
are deployment designs.

## GPU inference with local or direct archive inputs

```mermaid
flowchart LR
    O[Observatory or client's existing archive] -->|Direct client access| C[Client GPU or CPU]
    S[BOINC coordinator] -->|Task descriptor + signed frozen weights| C
    C -->|Optional scoring output + digests| S
```

A BOINC server can publish a Linux CUDA app version with a compatible PyTorch
runtime, GPU plan class and CPU fallback. A job descriptor pins the observation
or local dataset ID, patch range, preprocessing version, checkpoint hash and
minimum hardware capability. The client reads authorized data already present
or retrieves it directly from the observatory. A local streaming adapter would
handle the descriptor and make an Atlas NPZ; the current `ml-score` CLI starts
from a prepared package. GPU resource preferences and the local thread, batch,
and duty settings control participation.

For inference, model weights flow **to** the client. If the coordinator needs
science output, the client can send compact scores and flags without sending
spectrograms. Compare numerical outputs with explicit tolerances across CPU and
GPU implementations. BOINC's current bitwise validator tests homogeneous CPU
execution. License, access and bandwidth constraints on direct downloads are
part of the source policy.

## Federated training with a weights-only return channel

```mermaid
flowchart LR
    S[Training coordinator] -->|Signed base weights + round ID| C[Client trains a bounded local round]
    D[(Client-local background or labeled data)] --> C
    C -->|Clipped weight updates through secure aggregation| A[Aggregation quorum]
    A -->|Aggregate update| S
```

A weights-only round is training. Clients can adapt the CNN to local RFI
labels or the autoencoder to local unlabeled backgrounds. They verify the base
model, observe local compute budgets and send clipped updates for secure
aggregation. Raw observations stay with the data owner. A coordinator would
validate model version, tensor shape, update bounds, quorum and participant
eligibility before publishing the next signed checkpoint. Model updates can
leak information; an actual deployment needs a threat model, secure aggregation,
appropriate privacy controls and a separate evaluation corpus.
