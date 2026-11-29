# Addendum 5 (28 November 2026): memory, a full disk, and chunked execution of the test

The test started once (`test-run.log`). After about 90 cases the Ollama 0.40.18 model process had grown
to a 6 GB memory footprint on this 8 GB laptop; macOS swap grew to 7 GB and, because swap files live on
the system disk, the disk filled. One case
(`hotpotqa:5a7cba005542990527d55516:clean`) failed while writing (`OSError: [Errno 28] No space left on
device`); no other case was affected. The runner was stopped between cases, the models were unloaded
(swap fell to 1.7 GB, free disk rose to 8.3 GB), and the test continued with `run_test_chunked.py`: the
same frozen `run_v8.run_cases` call on chunks of 50 cases (after case 135: 10 cases, because memory grew back within one 50-case chunk), with the models unloaded after each chunk
(`test-run-chunked.log`). Completed cases are skipped; per-case code is unchanged.

The disk-full case is an infrastructure failure like a transport failure, but the runner's automatic
retry only matches network errors. Its failed record is kept in `runs/test/transport-failures/` and the
case is run once more at the end; this is the only case re-run for a non-network reason.
