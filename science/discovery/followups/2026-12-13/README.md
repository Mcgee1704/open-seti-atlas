# Short drifting signals toward 3I/ATLAS · 2026-12-13

[Bericht mit Abbildungen auf Deutsch](DE.md) · [Reproduction and field definitions](METHODS.md)

[Final candidate decisions and coverage](interpretation.json) · [Final report in German](ABSCHLUSS.md) · [Next observing-data slice](inventory.json)

The expanded survey searched 512 new windows in each of C and X, returning 115/1536 and 110/1536 target crossings versus 132/1536 and 68/1536 in references. Eight apparent repeating X events occupy four frequency neighborhoods. A persistent narrow carrier is visible in at least two reference pointings at each frequency after restoring the time-median spectrum. Preserve these as interference controls. The data do not identify their emitter. The independent ATA fixed-frequency test of the primary C maximum ranked 32/81, and the comet-frame test ranked 23/81. An eight-row model allowing two gaps recovered more simulated intermittent signals on fresh measured backgrounds. [Extended illustrated report in German](EXTENDED-DE.md) · [Event decisions](decisions.json) · [Persistent-carrier checks](x-controls.json) · [Independent beam measurements](ata-summary.json) · [Interrupted-line benchmark](gaps-summary.json)

A spectral template improved the recovery of simulated short lines in real GBT reference spectra. At exactly six reference exceedances per 128 windows in each detector, the 12.2 s, amplitude-8 injections were recovered in 26/64 versus 7/64 windows in C and 31/64 versus 3/64 in X (shape versus baseline). The empirical operating-point comparison is retrospective. The frozen first-OFF thresholds gave 30/64 versus 9/64 in C and 24/64 versus 1/64 in X, with 12 versus 15 held-out reference exceedances in C and 3 versus 3 in X. [Paired recoveries](operating-points.csv) · [Frozen thresholds and measured rates](summary.json)

The strongest C target score in the 64 in-band benchmark windows is a single 36.5 s track near 7466.285543 MHz at −0.20 Hz/s. Its frequency and drift did not repeat above threshold in either later target pointing. Refitting at that frequency yielded a larger score in one reference than in either later target. Both in-band receivers ranked 14th among 20 allocations of pointing labels for the strongest recurring shape track. These measurements provide no independent confirmation of a source toward 3I/ATLAS. [Measurements](events.csv) · [Forced ON/OFF comparisons](recurrence.csv) · [Label allocations](exchange.json)

![Measured target and reference spectra](waterfall.png)

The 45 original L-band windows reproduce the prior baseline in all six pointings. Two further sets (C and X, recorder blc21) sample regions outside the published receiver ranges and are instrument controls. The astrophysical C and X comparison uses blc25. The published GBT survey excluded its nine sky-filtered events as interference. Its integration times, scope and flux limits differ from this short-track experiment. [Bandpass amendment](bandpass-amendment.md) · [Original GBT study](https://seti.berkeley.edu/atlas/Breakthrough_Listen_Observations_of_3I_Atlas_with_the_GBT.pdf)

![Short-track recovery at matched false-alarm counts](recovery.png)
