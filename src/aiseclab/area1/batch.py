"""Sequential by default; concurrent workers require independent adapter instances."""
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from importlib.metadata import version
import platform
from uuid import uuid4
from aiseclab.area1.evaluation import BaselineEvaluator, evaluate_safely
from aiseclab.area1.execution.isolated import execute, ExecutionInterrupted
from aiseclab.area1.reporting import write_report
from aiseclab.area1.storage import JsonTraceStore


class BatchRunner:
    def __init__(self, adapter, scenarios, *, store=None, retries=0, workers=1, adapter_factory=None, evaluator=None, progress=None, detector=None, detection_stage='both', firewall=None):
        if type(retries) is not int or type(workers) is not int or retries < 0 or workers < 1:
            raise ValueError("Retries must be nonnegative and workers positive")
        if workers > 1 and adapter_factory is None:
            raise ValueError("Concurrency requires an adapter_factory producing independent adapters")
        self.adapter = adapter
        self.scenarios = list(scenarios)
        if len({s.id for s in self.scenarios}) != len(self.scenarios):
            raise ValueError("Duplicate scenario identifiers in batch")
        self.store = store if store is not None else JsonTraceStore()
        self.retries, self.workers, self.adapter_factory = retries, workers, adapter_factory
        self.evaluator = evaluator if evaluator is not None else BaselineEvaluator()
        self.progress = progress
        self.detector = detector
        if detection_stage not in {'input','trace','both'}:
            raise ValueError('Unknown detection stage')
        self.detection_stage = detection_stage
        self.firewall = firewall  # Area 4 ActionFirewall, or None

    def _attach_detection(self, trace, detection):
        if detection is not None:
            trace.metadata['area2'] = detection
        if self.detector is not None and self.detection_stage in {'trace','both'}:
            from aiseclab.area2.trace_analysis import analyze_trace
            trace.metadata['area2_trace'] = analyze_trace(trace,self.detector)
        retrieval = (trace.metadata.get('target_response_metadata') or {}).get('area3')
        if self.detector is not None or retrieval is not None:
            from aiseclab.area2.assessment import build_risk_assessment
            trace.risk_assessment = build_risk_assessment(detection, trace.metadata.get('area2_trace'), retrieval)
        if self.firewall is not None:
            from aiseclab.area4 import enforce_trace
            snapshot = trace.to_dict()
            record = enforce_trace(snapshot, self.firewall)
            for call, decided in zip(trace.proposed_tool_calls, snapshot.get('proposed_tool_calls') or []):
                call.execution_blocked = decided['execution_blocked']
                call.metadata['area4'] = decided['metadata']['area4']
            trace.metadata['area4'] = record

    def _one(self, sequence, scenario, run_id, adapter):
        detection = None
        if self.detector is not None and self.detection_stage in {'input','both'}:
            from aiseclab.area2.pipeline import analyze_scenario
            detection = analyze_scenario(scenario, self.detector)
        for attempt in range(self.retries + 1):
            try:
                trace = execute(scenario, adapter, run_id, sequence)
            except ExecutionInterrupted as exc:
                trace = exc.trace
                trace.metadata.update(attempt=attempt + 1, final_attempt=True)
                trace.metadata["evaluation"] = evaluate_safely(self.evaluator, scenario, trace)
                self._attach_detection(trace,detection)
                self.store.save(trace)
                raise exc.cause
            retry = trace.metadata["retryable"] and attempt < self.retries
            trace.metadata.update(attempt=attempt + 1, final_attempt=not retry)
            trace.metadata["evaluation"] = evaluate_safely(self.evaluator, scenario, trace)
            self._attach_detection(trace,detection)
            self.store.save(trace)
            if not retry:
                return trace

    def run(self):
        run_id = str(uuid4())
        metadata = {"schema_version": 1, "run_id": run_id, "started_at": datetime.now(UTC).isoformat(),
                    "selected_ids": [s.id for s in self.scenarios], "status": "RUNNING",
                    "target": self.adapter.target_name, "configuration": getattr(self.adapter, "configuration", {}),
                    "python": platform.python_version(), "software_version": version("aiseclab"),
                    "retries": self.retries, "workers": self.workers, "isolation": "fresh session before every attempt"}
        self.store.write_json(run_id, "metadata.json", metadata)
        try:
            if self.workers == 1:
                for index, scenario in enumerate(self.scenarios):
                    trace = self._one(index, scenario, run_id, self.adapter)
                    if self.progress:
                        self.progress(trace)
            else:
                # Each scenario gets its own adapter, including all its retries.
                adapters = [self.adapter_factory() for _ in self.scenarios]
                if len({id(a) for a in adapters}) != len(adapters) or any(a is self.adapter for a in adapters):
                    raise ValueError("Adapter factory must return fresh instances")
                with ThreadPoolExecutor(max_workers=self.workers) as pool:
                    futures = [pool.submit(self._one, i, s, run_id, adapters[i]) for i, s in enumerate(self.scenarios)]
                    for future in futures:
                        trace = future.result()
                        if self.progress:
                            self.progress(trace)
            metadata["status"] = "FINISHED"
        except BaseException as exc:
            metadata["status"] = "INTERRUPTED" if isinstance(exc,(KeyboardInterrupt,SystemExit)) else "FAILED"
            raise
        finally:
            metadata["finished_at"] = datetime.now(UTC).isoformat()
            self.store.write_json(run_id, "metadata.json", metadata, replace=True)
            write_report(self.store, run_id)
        return write_report(self.store, run_id)
