# Full shifted-grid follow-up

After seeing results from the selected neighbours, measure a separate
exhaustive half-step search with no peak preselection and no convolution
truncation. Use every one of the 65,536,000 shifted bins at all 81 long
rates on all six archived inputs. Use the same zero-drift denominator,
threshold and reporting conventions. Compare this alternative independently
to the common previous method, preserving previous short and long fits.
The two half-step alternatives must not be pooled as a single test.

Check the tiled engine against the plain engine on the unmodified
observation for all rate maxima, locations and sums. Validate the winning
positions at selected near-threshold windows with direct double-precision
time sums. Compare flags and localization of the two half-step approaches.
No new calibration. Report extra processing time separately. No changes
to the scheduled survey or the first-pass denominator.
