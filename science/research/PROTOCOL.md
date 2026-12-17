# Additional daily experiment · protocol 1

Scope: checked blc26 spectra for GBT scan sequence 0045–0050. All products
are auxiliary and local until the aggregate report passes verification.
Never edit the search, primary thresholds, original ratings, scan order,
existing queues or control labels. Run on CPU after primary data are saved.

1. Digital test sky. Hash-select real OFF windows, separate recorder blocks
   into development, calibration and evaluation sets. Preserve an unaltered
   copy for each injection. Add a narrow Gaussian response in linear power
   at four strengths in local robust noise units. Evaluate continuous tones,
   linear slopes, short bursts, frequency steps, parabolas and pulse trains.
   Detector inputs contain no truth. Require a strict threshold crossing
   and an anchor within two bins. A control mark can be RFI or a real line.
2. Fit a local regularized classifier of OFF recurrence from ON features.
   Keep the same block split across dates. Report held-out Brier score and
   the constant-rate predictor. Treat labels as proxies. No suppression.
3. Persist measurement and target identifiers. Compare topocentric anchors,
   time, roles, target beams and simultaneous controls. Separate repeated
   reductions from epochs. A frequency match is never a confirmation.
4. Supplement each measured window with fixed non-linear templates and a
   shape-independent concentration statistic. Retain every existing hit
   and every auxiliary method's best score, even below threshold.
5. Generate bounded parameter mutations, select on development cases only,
   calibrate on untouched controls and evaluate once per section. Compare
   union recovery and the paired change in control flags. An exploratory
   result never replaces a detector. Never recycle evaluation outcomes
   as training feedback. Do not execute generated code.
6. Render a public English atlas from an explicit aggregate allowlist.
   Only verified pointing metadata can populate the sky. Distinguish
   unmeasured, measured, marked, unconfirmed and control-only outcomes.

Calibrate each tested detector bank on the maxima of matched original
windows. Use the empirical 95th percentile (higher order statistic) and
strict greater-than. Preserve all earlier marks in any combined list.
Report paired controls including increments, all denominators and sampling
limits. Use 1,000 block bootstrap replicates for recovery changes where
at least two evaluation blocks exist. Compare with the auxiliary straight
template bank only. This experiment does not estimate full survey completeness.

Exploratory amendment following the first pooled trial on 16 December
reductions. The tail of the concentration statistic dominated the pooled
threshold. Preserve that comparison and its flags. Additionally test the
same templates without concentration under their own threshold. Take
the union of both sets before evaluating the generated method. The
amendment used knowledge of initial results. Treat the second comparison
and downstream results on this section as exploratory. Freeze this version
before the next section. A larger control burden is an expected cost of
taking unions. Make no fixed-false-alarm sensitivity claim.
