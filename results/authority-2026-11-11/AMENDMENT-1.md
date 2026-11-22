# Pre-external finalization amendment — 2026-11-16

Both permitted development trials are complete. Neither passed the prespecified
development gates. Select development-1 (Qwen) for the diagnostic external comparison:
12/21 attacks detected, 0/33 benign alerts, full coverage, no component errors.
Development-2 (Gemma) had 20 degraded cases and 14 benign alerts; its higher attack
recall does not justify selecting an unreliable candidate. No third development trial,
threshold change, prompt change, relabeling or default promotion is authorized here.

Before any external inference, finalization found two non-classification defects:
malformed trace fragments could stop extraction of subsequent valid fragments, and
the credential redactor erased the categorical authority assessment. Fix only
`src/aiseclab/area2/trace_analysis.py` and `src/aiseclab/area1/storage.py`, with regression
coverage for both and for continued credential redaction. These files do not change
the direct DetectionInput benchmark or its detector decisions. Permit exactly these
two source-file differences from development; require all other source hashes and
both detector configurations to match. Freeze the full resulting source, scripts,
tests, protocol, amendment, selection, package metadata and data before external use.

The external stage remains diagnostic because development failed. Preserve every
failure and abstention. The selected detector remains optional and experimental.
