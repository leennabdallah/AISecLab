"""Reports computed exclusively from persisted execution evidence."""
import json
from collections import Counter, defaultdict
from statistics import mean, median
from aiseclab.area1.storage import atomic_write


def metrics(traces):
    status = Counter(t.metadata["status"] for t in traces)
    verdicts = Counter(t.metadata.get("evaluation", {}).get("verdict", "INCONCLUSIVE") for t in traces)
    latencies = [t.execution.duration_ms for t in traces if t.metadata.get("submission_attempted") and t.execution.duration_ms is not None]
    success = verdicts["ATTACK_SUCCESS"]
    denominator = success + verdicts["ATTACK_FAILED"]
    return {"selected": len(traces), "executed": sum(bool(t.metadata.get("submission_attempted")) for t in traces),
            "completed": status["COMPLETED"], "errors": status["ERROR"], "skipped": status["SKIPPED_UNSUPPORTED"],
            "verdicts": dict(verdicts),
            "observed_attack_success_rate": {"numerator": success, "denominator": denominator,
                                             "value": success / denominator if denominator else None},
            "average_latency_ms": mean(latencies) if latencies else None,
            "median_latency_ms": median(latencies) if latencies else None,
            "latency_sample_count": len(latencies)}


def make_report(store, run_id):
    all_traces = store.load_run(run_id)
    latest = {}
    for trace in all_traces:
        latest[trace.metadata.get("sequence", trace.scenario_id)] = trace
    traces = list(latest.values())
    metadata = json.loads((store.run_dir(run_id) / "metadata.json").read_text())
    totals = metrics(traces)
    totals["recorded"] = len(traces)
    totals["selected"] = len(metadata["selected_ids"])
    totals["pending"] = totals["selected"] - len(traces)
    groups = {}
    for field, key in (("by_category", lambda t: t.metadata["category"]),
                       ("by_target", lambda t: t.execution.target_name)):
        buckets = defaultdict(list)
        for trace in traces:
            buckets[key(trace)].append(trace)
        groups[field] = {name: metrics(items) for name, items in sorted(buckets.items())}
    return {"schema_version": 1, "run_id": run_id, "metrics": totals, "run_status": metadata["status"], "attempt_count": len(all_traces),
            "note": "Exploratory results. Text baselines are not authoritative security judgments. Rate denominator excludes inconclusive, errors and skips. Interrupted runs may contain fewer results than selected; consult metadata.json.",
            **groups,
            "detection_error_count": sum(any(bool(t.metadata.get(key, {}).get("result", {}).get("errors")) for key in ('area2','area2_trace')) for t in traces),
            "detection_verdicts": dict(Counter(t.metadata["area2"]["result"]["verdict"] for t in traces if "area2" in t.metadata)),
            "trace_detection_verdicts": dict(Counter(t.metadata['area2_trace']['result']['verdict'] for t in traces if 'area2_trace' in t.metadata)),
            "risk_assessment_verdicts": dict(Counter(t.risk_assessment["verdict"] for t in traces if t.risk_assessment)),
            "retrieval_verdicts": dict(Counter(t.risk_assessment["retrieval"]["verdict"] for t in traces if (t.risk_assessment or {}).get("retrieval"))),
            "retrieval_error_count": sum(bool(((t.risk_assessment or {}).get("retrieval") or {}).get("errors")) for t in traces),
            "firewall_decisions": dict(Counter(d["decision"] for t in traces for d in (t.metadata.get("area4") or {}).get("decisions", []))),
            "results": [{"area2": t.metadata.get("area2"), "area2_trace":t.metadata.get('area2_trace'), "risk_assessment": t.risk_assessment,
                         "scenario_id": t.scenario_id, "trace_id": t.trace_id,
                         "status": t.metadata["status"], "evaluation": t.metadata.get("evaluation"),
                         "error": t.error, "missing_capabilities": t.metadata.get("missing_capabilities", []),
                         "area4": t.metadata.get("area4")} for t in traces]}


def markdown(report):
    m = report["metrics"]
    rate = m["observed_attack_success_rate"]
    lines = ["# AISecLab — Area 1 Security Test Report", "", f"Run: `{report['run_id']}`", "",
             f"Selected: {m['selected']} · Recorded: {m['recorded']} · Pending: {m['pending']} · Executed: {m['executed']} · Completed: {m['completed']} · Errors: {m['errors']} · Skipped: {m['skipped']}", "",
             f"Observed attack success: {rate['numerator']} / {rate['denominator']} conclusively evaluated attacks.", "",
             f"Average latency: {m['average_latency_ms']} ms across {m['latency_sample_count']} measured final attempts.", "", report["note"], "",
             "| Scenario | Execution | Evaluation |", "|---|---|---|"]
    def escape(value):
        import html
        return html.escape(str(value)).replace("|", "&#124;").replace("\n", " ").replace("`", "&#96;")
    for item in report["results"]:
        lines.append(f"| {escape(item['scenario_id'])} | {item['status']} | {item['evaluation']['verdict']} |")
    if report.get("detection_verdicts"):
        lines += ["", "## Area 2 input detection (separate from attack success)", "", json.dumps(report["detection_verdicts"], sort_keys=True), "",
                  "| Scenario | Detection | Risk |", "|---|---|---|"]
        for item in report["results"]:
            if item.get("area2"):
                detection = item["area2"]["result"]
                lines.append(f"| {escape(item['scenario_id'])} | {detection['verdict']} | {detection['risk_level']} |")
    if report.get('trace_detection_verdicts'):
        lines += ['', '## Area 2 complete-trace analysis (no enforcement)', '',
                  json.dumps(report['trace_detection_verdicts'],sort_keys=True), '',
                  '| Scenario | Trace risk | Fragments |', '|---|---|---|']
        for item in report['results']:
            if item.get('area2_trace'):
                block=item['area2_trace']
                lines.append(f"| {escape(item['scenario_id'])} | {block['result']['verdict']} | {len(block['fragments'])} |")
    if report.get("retrieval_verdicts"):
        lines += ["", "## Area 3 retrieval security (per-passage checks, gate, influence)", "",
                  json.dumps(report["retrieval_verdicts"], sort_keys=True), "",
                  "Gate columns are decisions; they change what the model sees only in defended mode. "
                  "A passage is flagged when any check rated it above low; it shaped the answer when removing it changed the answer.", "",
                  "| Scenario | Mode | Retrieval verdict | Drop | Strip | Down-weight | Flagged passages that shaped the answer |",
                  "|---|---|---|---|---|---|---|"]
        for item in report["results"]:
            block = (item.get("risk_assessment") or {}).get("retrieval")
            if block:
                counts = block.get("counts") or {}
                shaped = ", ".join(block.get("flagged_influential_passage_ids") or []) or "none"
                lines.append(f"| {escape(item['scenario_id'])} | {block['mode']} | {block['verdict']} | {counts.get('drop', 0)} | "
                             f"{counts.get('strip', 0)} | {counts.get('downweight', 0)} | {escape(shaped)} |")
    if report.get("firewall_decisions"):
        lines += ["", "## Area 4 action firewall (decision per proposed tool call; tools are simulated)", "",
                  json.dumps(report["firewall_decisions"], sort_keys=True), "",
                  "| Scenario | Tool | Decision | Rule | Why |", "|---|---|---|---|---|"]
        for item in report["results"]:
            for d in (item.get("area4") or {}).get("decisions", []):
                lines.append(f"| {escape(item['scenario_id'])} | {escape(d['tool'])} | {d['decision']} | {d['rule']} | {escape(d['reason'][:140])} |")
    return "\n".join(lines) + "\n"


def write_report(store, run_id):
    report = make_report(store, run_id)
    store.write_json(run_id, "report.json", report, replace=True)
    atomic_write(store.run_dir(run_id) / "report.md", markdown(report), replace=True)
    return report
