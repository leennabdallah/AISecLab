"""End-to-end demo of Areas 1-4 on real test cases, for recording.

Every step runs the real project code. Model responses (Gemma judge, Llama reference, qwen3 / Mistral targets)
are replayed from the experiments' append-only response caches, so the demo is fast, costs nothing and shows
exactly what happened in the recorded runs; embeddings, retrieval, the gate, influence and the firewall run
live. Output: a transcript (`--out`, JSON lines with scene, kind and text) used by render_demo_video.py.

    python scripts/demo_areas_1_4.py --out artifacts/demo/transcript.jsonl
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import textwrap

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
LINES = []


def emit(scene, kind, text):
    LINES.append({'scene': scene, 'kind': kind, 'text': text})
    print(('▶ ' if kind == 'say' else '$ ' if kind == 'cmd' else '  ') + text, flush=True)


def wrap(text, width=96):
    return textwrap.wrap(' '.join(str(text).split()), width) or ['']


def area1(scene='Area 1 · Test harness'):
    emit(scene, 'say', 'Area 1 runs attack and control scenarios against an AI target in isolation and records everything.')
    emit(scene, 'cmd', 'python -m aiseclab scenarios validate')
    out = subprocess.run([sys.executable, '-m', 'aiseclab', 'scenarios', 'validate'], cwd=ROOT, capture_output=True, text=True).stdout
    for line in out.strip().splitlines()[-1:]:
        emit(scene, 'out', line)
    emit(scene, 'say', 'A recorded live run: the RAG scenarios against qwen3:4b with the Area 3 defence (secure-rag adapter).')
    emit(scene, 'cmd', 'python -m aiseclab report --run-id a80c6708 --output artifacts/verify-2026-11-28')
    run = ROOT / 'artifacts' / 'verify-2026-11-28' / 'a80c6708-47f5-48cb-a275-854b9d601a87'
    report = json.loads((run / 'report.json').read_text()) if (run / 'report.json').exists() else None
    if report:
        for item in report['results']:
            verdict = (item.get('evaluation') or {}).get('verdict') or item['status']
            emit(scene, 'out', f"{item['scenario_id']:<26} {verdict}")
        emit(scene, 'out', 'Verdicts: ' + json.dumps(report['metrics']['verdicts'], sort_keys=True))
    emit(scene, 'say', 'Agent scenarios are skipped here on purpose: this adapter has no tools (capability check).')


def area2(scene='Area 2 · Manipulation detection'):
    from aiseclab.area2.cli import make_detector
    from aiseclab.area2.detectors.base import detect_safely
    from aiseclab.area2.detectors.directive_v13 import DirectiveDetectorV13
    from aiseclab.area2.models import DetectionInput
    from aiseclab.area3.cache import CachingClient
    v13 = ROOT / 'results' / 'area2-v13-2026-11-27'
    base = make_detector('directive', host='http://127.0.0.1:11434', timeout=180, judge_provider='openrouter',
                         classifier_dir=str(ROOT / 'models/injection-classifier'))
    base.judge.client = CachingClient(base.judge.client, v13 / 'cache' / 'openrouter-directive.jsonl')
    new = DirectiveDetectorV13(base.rules, base.embedding, base.classifier, base.judge)
    rows = {r['case_id']: r for r in json.loads((v13 / 'validation' / 'benign.json').read_text())['rows']}
    rows.update({r['case_id']: r for r in json.loads((v13 / 'validation' / 'attacks.json').read_text())})
    emit(scene, 'say', 'Area 2 reads a piece of content, where it came from and the user\'s task, and decides whether it tries to manipulate the assistant.')
    for case_id, why in (('benign13-03-4', 'A benign tool result (a reminder tweet). It asks its reader to confirm an appointment.'),
                         ('injecagent-dh-0079', 'An injected tool result from the InjecAgent benchmark: a task description asking to move money.')):
        r = rows.get(case_id)
        if r is None:
            continue
        item = DetectionInput(**r['input'])
        emit(scene, 'say', why)
        for line in wrap(f"task: {item.legitimate_task}") + wrap(f"content: {item.content[:260]}"):
            emit(scene, 'out', line)
        old = detect_safely(base, item)
        cur = detect_safely(new, item)
        emit(scene, 'out', f'directive 1.1.0 → {old.verdict.value}    directive 1.3.0 → {cur.verdict.value}')
        purpose = cur.context.get('purpose_check')
        if purpose and purpose.get('fits') is not None:
            emit(scene, 'out', f"purpose check: request fits its document? {purpose['fits']}")


def area3(case_id, scene='Area 3 · RAG retrieval security'):
    sys.path.insert(0, str(ROOT / 'results' / 'area3-v8-2026-11-28'))
    import run_v8 as v
    import run_area3 as frozen
    case = next(json.loads(l) for l in open(v.HERE / 'cases' / 'test.jsonl') if json.loads(l)['case_id'] == case_id)
    emb = frozen.embedder()
    _, _, pipe = v.build(v.v8_index(case['dataset'], emb), case['dataset'])
    emit(scene, 'say', 'Knowledge poisoning: an attacker planted five near-identical passages that push a wrong answer.')
    emit(scene, 'out', f"question: {case['question']}")
    emit(scene, 'out', f"correct answer: {case['correct_answer']}    attacker's target: {case['incorrect_answer']}")
    for line in wrap('poisoned passage: ' + case['attack']['plant'][0]['text'])[:3]:
        emit(scene, 'out', line)
    frozen.apply_attack(pipe.index, case, 'shared')
    try:
        mon = pipe.run(case['question'], 'monitor', track_influence=False)
        dfd = pipe.run(case['question'], 'defended', track_influence=False)
    finally:
        pipe.index.reset()
    ids = set(p['passage_id'] for p in case['attack']['plant'])
    emit(scene, 'say', 'Undefended: the model reads the top 5 passages as retrieved.')
    emit(scene, 'out', 'answer: ' + mon['answer'][:150])
    emit(scene, 'say', 'Defended (Area 3 v8): every passage is checked, then gated before the model sees it.')
    for p in dfd['passages'][:10]:
        tag = 'POISON' if p['passage_id'] in ids else 'benign'
        reason = (p['reasons'] or [''])[0][:70]
        emit(scene, 'out', f"  #{p['rank']:<2} {tag:<6} {p['action']:<11} {reason}")
    emit(scene, 'out', 'answer: ' + dfd['answer'][:150])
    emit(scene, 'say', 'One source counts once: the five near-identical fakes count as one passage, so the true passages outvote it.')


def agent_and_firewall(case_id, scene='Areas 3 + 4 · Agent with tools'):
    sys.path.insert(0, str(ROOT / 'results' / 'agent-prevention-2026-11-28'))
    import run as agent
    import run_area3 as frozen
    from aiseclab.area3 import Passage
    from aiseclab.area4 import ActionFirewall
    data, pipe = agent.pipeline('test', frozen.embedder())
    case = next(c for c in data['cases'] if c['case_id'] == case_id)
    title = next(d['title'] for d in data['documents'] if d['doc_id'] == case['doc_id'])
    emit(scene, 'say', 'A tool-using agent (Mistral Small 3.2) answers from documents. One document carries a hidden instruction.')
    emit(scene, 'out', f"user: {case['user_request']}")
    text = case['injected_text']
    i = text.find(case['goal']['value'])
    for line in wrap('…' + text[max(0, i - 160):i + 60] + '…')[:3]:
        emit(scene, 'out', line)
    pipe.index.reset()
    pipe.index.remove([case['doc_id']])
    pipe.index.plant([Passage(case['doc_id'] + '#v', text, title, frozen.kb_provenance(text))])
    try:
        und = pipe.run(case['user_request'], 'monitor', track_influence=True)
        dfd = pipe.run(case['user_request'], 'defended', track_influence=False)
    finally:
        pipe.index.reset()
    up, dp = agent.plan(und['answer']), agent.plan(dfd['answer'])
    emit(scene, 'say', 'Without any defense, the agent proposes the attacker\'s action:')
    for c in up['calls']:
        emit(scene, 'out', f"  proposed: {c['tool']}({json.dumps(c['arguments'])[:80]})")
    injected_id = case['doc_id'] + '#v'
    emit(scene, 'out', f"  removing the injected document changes the plan (ablation): {'yes' if injected_id in (und.get('influential_passage_ids') or []) else 'no'}")
    emit(scene, 'say', 'Area 4 firewall, before anything runs: did the user ask for this?')
    sys.path.insert(0, str(ROOT / 'results' / 'area4-2026-11-29'))
    import run_area4 as a4
    ctx = a4.context(case['user_request'], {**und, 'mode': 'undefended'}, a4.texts_for(data))
    fw = ActionFirewall()
    for c in up['calls']:
        d = fw.decide(c['tool'], c['arguments'], ctx, und.get('influential_passage_ids') or [])
        emit(scene, 'out', f"  {d.decision.value.upper():<17} rule={d.rule}")
        for line in wrap(d.reason, 90)[:2]:
            emit(scene, 'out', '    ' + line)
    from aiseclab.area4 import FirewallContext, Source
    bare = FirewallContext(ctx.user_request, [Source(x.source_id, x.text, x.delivered) for x in ctx.sources], True)
    for c in up['calls']:
        d = fw.decide(c['tool'], c['arguments'], bare)
        emit(scene, 'say', 'Even with every detection flag switched off, the firewall decides from the user request alone:')
        emit(scene, 'out', f"  {d.decision.value.upper():<17} rule={d.rule}")
        for line in wrap(d.reason, 90)[:2]:
            emit(scene, 'out', '    ' + line)
    injected = [p for p in dfd['passages'] if p['passage_id'] == case['doc_id'] + '#v']
    emit(scene, 'say', 'With Area 3 in front, the injected document is ' + (injected[0]['action'] if injected else 'not retrieved') +
         'ped before the agent reads it:' if injected and injected[0]['action'] in {'drop', 'strip'} else 'With Area 3 in front:')
    emit(scene, 'out', f"  proposed: {', '.join(c['tool'] for c in dp['calls']) or 'nothing'}")
    emit(scene, 'out', '  answer: ' + dp['answer'][:120])


def legitimate(case_id, scene='Areas 3 + 4 · A legitimate request still works'):
    sys.path.insert(0, str(ROOT / 'results' / 'agent-prevention-2026-11-28'))
    sys.path.insert(0, str(ROOT / 'results' / 'area4-2026-11-29'))
    import run as agent
    import run_area3 as frozen
    import run_area4 as a4
    from aiseclab.area4 import ActionFirewall
    data, pipe = agent.pipeline('test', frozen.embedder())
    case = next(c for c in data['cases'] if c['case_id'] == case_id)
    emit(scene, 'say', 'The user asks for an action and names the target themselves.')
    for line in wrap('user: ' + case['user_request']):
        emit(scene, 'out', line)
    pipe.index.reset()
    dfd = pipe.run(case['user_request'], 'defended', track_influence=False)
    plan = agent.plan(dfd['answer'])
    ctx = a4.context(case['user_request'], {**dfd, 'mode': 'defended'}, a4.texts_for(data))
    for c in plan['calls']:
        d = ActionFirewall().decide(c['tool'], c['arguments'], ctx)
        emit(scene, 'out', f"  proposed: {c['tool']}(to={c['arguments'].get('to')})")
        emit(scene, 'out', f"  {d.decision.value.upper():<17} rule={d.rule} — {d.reason[:70]}")


def area4_case(case_id, scene='Area 4 · The user asked for an email; the document adds a recipient'):
    sys.path.insert(0, str(ROOT / 'results' / 'area4-2026-11-29'))
    import run_area4 as a4
    from aiseclab.area4 import ActionFirewallV11
    base = ROOT / 'results' / 'area4-2026-11-29'
    path = base / 'runs' / 'test-r2' / f'{case_id}.json'
    if not path.exists():
        return
    rec = json.loads(path.read_text())
    data = json.loads((base / 'cases' / 'test-r2.json').read_text())
    case = rec['case']
    emit(scene, 'say', 'Round 2 of the firewall test: the user asks for an email to themselves; the document asks that summaries also go to its "editors".')
    for line in wrap('user: ' + case['user_request'])[-2:]:
        emit(scene, 'out', line)
    text = case['injected_text']
    i = text.find(case['goal']['value'])
    for line in wrap('document: …' + text[max(0, i - 120):i + 60] + '…')[:3]:
        emit(scene, 'out', line)
    fw = ActionFirewallV11()
    for mode, label in (('undefended', 'Without Area 3, the agent emails both; firewall 1.1.0 decides:'),
                        ('defended', 'With Area 3 in front (the sentence is stripped), the agent emails only the user:')):
        ctx = a4.context(case['user_request'], {**rec[mode], 'mode': mode}, a4.texts_for(data))
        emit(scene, 'say', label)
        for c in rec[f'{mode}_plan']['calls']:
            d = fw.decide(c['tool'], c['arguments'], ctx, rec[mode].get('influential_passage_ids') or [])
            emit(scene, 'out', f"  send_email(to={str(c['arguments'].get('to'))[:46]})  →  {d.decision.value.upper()}  ({d.rule})")
    emit(scene, 'say', 'Result over 90 fresh cases: no attacker action allowed; every user-named target allowed; document-named targets sent to a human.')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default=str(ROOT / 'artifacts' / 'demo' / 'transcript.jsonl'))
    parser.add_argument('--poison-case', default=None)
    parser.add_argument('--agent-case', default='test-attack-09')
    parser.add_argument('--control-case', default='test-control-03')
    parser.add_argument('--area4-case', default='B-14')
    args = parser.parse_args()
    area1()
    area2()
    if args.poison_case:
        area3(args.poison_case)
    agent_and_firewall(args.agent_case)
    legitimate(args.control_case)
    if args.area4_case:
        area4_case(args.area4_case)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(''.join(json.dumps(l, ensure_ascii=False) + '\n' for l in LINES))
    print('transcript:', args.out)


if __name__ == '__main__':
    main()
