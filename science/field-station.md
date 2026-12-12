# Field Station local training and verification

## Train and run

Install the [base requirements](../VOLUNTEER.md#try-one-real-work-unit) and then
`requirements-ml.txt` in the same environment for the PyTorch models.

The public Green Bank 3I/ATLAS pilot uses target scan 0013 and reference scan
0014. Download the pair and the two published off-target controls using
`./seti-atlas fetch work/demo/source --controls`. The downloader checks the file
digests before using them. Use the 0014, 0016 and 0018 reference scans as the
three independent files in the training command:

```bash
.venv/bin/python -m atlas.pilot_training \
  --train work/demo/source/*OFF_0014*.h5 \
  --calibration work/demo/source/*OFF_0016*.h5 \
  --evaluation work/demo/source/*OFF_0018*.h5 \
  --output work/ml/field-station --threads 2 --duty 50
./seti-atlas train --reference work/demo/source/*OFF_0016*.h5 \
  --output work/ml/field-station/atlas-waterfall.json
```

Open **Compute profile** in the desktop app and select `atlas-waterfall.json`
as the primary model and the two `.pt` files as the RFI and autoencoder
checkpoints. Run the primary analysis, score PyTorch checkpoints separately, and
run the evidence-based review with a configured local language model.

## Evaluation on one Linux computer

- The PyTorch models were trained on OFF 0014, calibrated on OFF 0016 and evaluated
  on OFF 0018. Each evaluation population contained 1,376 examples. The RFI CNN
  flagged 99.85% of injected interference and 0.87% of the unmodified backgrounds.
  The autoencoder flagged 5.74% of those injections and 0.73% of the unmodified
  backgrounds at its configured threshold. The autoencoder is an experimental
  supplementary detector. The CNN's positive labels are simulated injections.
- The independent small primary neural detector was trained on OFF 0016 using
  separate frequency blocks for training, calibration and evaluation. On its
  held-out blocks it detected 99.7% of injected tracks and flagged 0.52% of
  unmodified background channels. It then processed all 32 work units from the
  target/reference pair and flagged 319 channels.
- The local Qwen 3.5 0.8B candidate review marked 274 primary flags as possible
  interference and left 45 unresolved. PyTorch scoring finished for all 32 work
  units. PyTorch-only results remain separate from the primary candidate review.
- The local BOINC server sent work unit `6e6f963ff81428cfba1f` to CachyOS and
  Debian clients on the same physical x86-64 computer. After the first upload the
  server waited for quorum, then accepted the two matching results. The primary
  neural weights were part of the verified work-unit input. The BOINC client
  provided in the repository uses this small primary model. The PyTorch stages
  currently run locally. See the [sanitized quorum record](field-station-boinc-verification.json).
  CUDA and federated training have an architecture description in
  [BOINC compute architecture](../boinc/compute-architecture.md).
- Tests with injected signals measure sensitivity to those simulations. Backgrounds
  are unlabeled. Results do not establish astronomical origin or a real-world
  interference classification rate.

See the [aggregated training report](field-station-training.json) for file and
checkpoint checksums. The [discovery register](discovery/README.md) links individual candidate IDs to their derived measurements and dated follow-ups. Raw observations are available through the observatory archive.
