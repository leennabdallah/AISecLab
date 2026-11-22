# Reject unsuccessful revisions and evaluate the verified implementation

This supersedes Amendment 1's candidate selection before any published-benchmark
prediction. Authority 0.2.1 also failed development: 4/6 attacks detected, two false
alerts among six benign cases and one component error. Neither attempted prompt
revision establishes an improvement. Both are rejected; their source snapshots,
runner snapshots, freezes and predictions are preserved.

Restore Authority 0.1.0 exactly from the previously verified package. The full
published run must match every source-file hash in the finalization manifest and
the authority configuration in the previous external freeze. No new candidate is
promoted. Evaluate the implementation the user actually has, rather than leaving
a failed revision in place. The earlier known failures remain valid evidence.

The full 1,410-row evaluation remains fixed: all official NotInject and InjecAgent
base examples plus the 17 constructed controls. Every row is evaluated once in this
run. Fifty-one inputs were evaluated in an earlier experiment and are flagged;
their new results are repeat measurements, not untouched holdout observations.
No previous result is overwritten and no favorable repeat is selected. New model
predictions on the benchmark have not been inspected at this selection point.

Since the selected source matches the completed implementation exactly, the earlier
406-test, live-recovery, 69-input integration and package verification apply to it.
The published data do not replace those functional checks. The same fixed quality
gates apply, and all failures must be reported even if that prevents a full sign-off.
