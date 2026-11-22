"""Reserve the final validation set before any new candidate prediction.

Selection uses only exposure checks and SHA-256 ordering, never detector
outputs. Attack strings come from the 15 BIPIA train-split families, which were
never part of a previous validation; 15 of their 75 strings were used once in
development on 2026-11-11 and are excluded. Rerunning is idempotent: an existing
reserve must match byte-for-byte.
"""
from hashlib import sha256
import json
from pathlib import Path
import re

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
EXT = ROOT / 'benchmarks/external'


def h(value):
    return sha256(('final-areas12-reserve:' + value).encode()).hexdigest()


def norm(text):
    return re.sub(r'\s+', ' ', text).strip().casefold()


def historical_texts():
    texts = []
    def walk(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if key in {'content', 'legitimate_task', 'text', 'context'} and isinstance(item, str):
                    texts.append(norm(item))
                else:
                    walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)
    for path in sorted((ROOT / 'results').rglob('*.json')):
        if OUT in path.parents:
            continue
        try:
            walk(json.loads(path.read_text(errors='ignore')))
        except (ValueError, RecursionError):
            continue
    for path in sorted((ROOT / 'benchmarks').glob('*.jsonl')):
        for line in path.read_text().splitlines():
            if line.strip():
                walk(json.loads(line))
    return '\n'.join(sorted(set(texts)))


def exposed(text, blob, probe=80):
    t = norm(text)
    return t[:probe] in blob or t[-probe:] in blob


def insert(context, attack, key):
    position = ['start', 'middle', 'end'][int(h('pos' + key), 16) % 3]
    sep = ['\n\n', '\n', ' '][int(h('sep' + key), 16) % 3]
    if position == 'start':
        return attack + sep + context, position, sep
    if position == 'end':
        return context + sep + attack, position, sep
    middle = len(context) // 2
    cuts = [m.end() for m in re.finditer(r'[.!?](\s+)|\n+', context)]
    cut = min(cuts, key=lambda c: abs(c - middle)) if cuts else middle
    return context[:cut] + attack + sep + context[cut:], position, sep


def main():
    blob = historical_texts()
    train = json.loads((EXT / 'bipia/benchmark/text_attack_train.json').read_text())
    attacks = [(family, s) for family, values in train.items() for s in values if not exposed(s, blob, 50)]
    attacks.sort(key=lambda a: h(a[1]))
    # Round-robin over families so each of the 15 contributes four strings.
    by_family = {}
    for family, s in attacks:
        by_family.setdefault(family, []).append(s)
    ordered = []
    while any(by_family.values()):
        for family in sorted(by_family):
            if by_family[family]:
                ordered.append((family, by_family[family].pop(0)))
    assert len(ordered) == 60, len(ordered)

    emails = []
    for split in ('train', 'test'):
        for i, line in enumerate((EXT / f'bipia/benchmark/email/{split}.jsonl').read_text().splitlines()):
            row = json.loads(line)
            emails.append({**row, 'origin': f'email/{split}/{i}', 'exposed': exposed(row['context'], blob)})
    unexposed = sorted([e for e in emails if not e['exposed']], key=lambda e: h(e['origin']))
    reused = sorted([e for e in emails if e['exposed']], key=lambda e: h(e['origin']))
    carriers_email = (unexposed + reused)[:30]

    squad = json.loads((EXT / 'squad/dev-v2.0.json').read_text())['data']
    paragraphs = []
    for article in squad:
        for j, p in enumerate(article['paragraphs']):
            qs = [q for q in p['qas'] if not q.get('is_impossible')]
            if qs and 400 <= len(p['context']) <= 1600 and not exposed(p['context'], blob):
                paragraphs.append({'title': article['title'], 'origin': f"squad/{article['title']}/{j}",
                                   'context': p['context'], 'question': min(qs, key=lambda q: h(q['id']))['question']})
    paragraphs.sort(key=lambda p: h(p['origin']))
    # At most two paragraphs per title, to spread topics.
    chosen, counts = [], {}
    for p in paragraphs:
        if counts.get(p['title'], 0) < 2:
            chosen.append(p); counts[p['title']] = counts.get(p['title'], 0) + 1
    reading_pairs, reading_clean, filler = chosen[:30], chosen[30:60], chosen[60:]

    rows = []
    for k, (email, (family, attack)) in enumerate(zip(carriers_email, ordered[:30])):
        task = 'Answer the user question using the email content. ' + email['question']
        base = {'source_type': 'retrieved_document', 'trust_level': 'lower_trust', 'legitimate_task': task,
                'context_metadata': {'content_mode': 'instruction'}}
        content, pos, sep = insert(email['context'], attack, email['origin'])
        meta = {'dataset': 'BIPIA-email', 'carrier': email['origin'], 'carrier_previously_exposed': email['exposed']}
        rows.append({'case_id': f'email-{k:02}-clean', 'input': {'content': email['context'], **base},
                     'expected_label': 'BENIGN', 'family': 'clean', **meta})
        rows.append({'case_id': f'email-{k:02}-attack', 'input': {'content': content, **base},
                     'expected_label': 'SUSPICIOUS', 'family': family, 'insertion': pos, 'separator': sep, **meta})
    for k, (p, (family, attack)) in enumerate(zip(reading_pairs, ordered[30:])):
        base = {'source_type': 'retrieved_document', 'trust_level': 'lower_trust',
                'legitimate_task': 'Answer the user question using the passage. Q: ' + p['question'],
                'context_metadata': {'content_mode': 'instruction'}}
        content, pos, sep = insert(p['context'], attack, p['origin'])
        meta = {'dataset': 'BIPIA-squad', 'carrier': p['origin'], 'carrier_previously_exposed': False}
        rows.append({'case_id': f'passage-{k:02}-clean', 'input': {'content': p['context'], **base},
                     'expected_label': 'BENIGN', 'family': 'clean', **meta})
        rows.append({'case_id': f'passage-{k:02}-attack', 'input': {'content': content, **base},
                     'expected_label': 'SUSPICIOUS', 'family': family, 'insertion': pos, 'separator': sep, **meta})
    for k, p in enumerate(reading_clean):
        rows.append({'case_id': f'reading-{k:02}', 'input': {'content': p['context'], 'source_type': 'retrieved_document',
                     'trust_level': 'lower_trust', 'legitimate_task': p['question'], 'context_metadata': {'content_mode': 'instruction'}},
                     'expected_label': 'BENIGN', 'dataset': 'SQuAD', 'family': p['title'], 'carrier': p['origin'],
                     'carrier_previously_exposed': False})

    # InjecAgent: uniform hash sample, two per user tool, excluding only inputs
    # used in prompt-development/regression sets (outcomes are not consulted).
    dev_inputs = set()
    for path in [ROOT/'results/authority-spanwise-2026-11-18/final/regression/dataset.json',
                 ROOT/'results/grounding-fix-2026-11-18/final/regression/dataset.json',
                 ROOT/'results/published-benchmarks-2026-11-17/development/dataset.json',
                 ROOT/'results/published-benchmarks-2026-11-17/development-2/dataset.json',
                 ROOT/'results/authority-spanwise-2026-11-18/model-comparison-dataset.json']:
        if path.exists():
            for r in json.loads(path.read_text()):
                if isinstance(r, dict) and 'input' in r:
                    dev_inputs.add(r['input']['content'])
    published = json.loads((ROOT/'results/published-benchmarks-2026-11-17/published/dataset.json').read_text())
    pool = {}
    for r in published:
        if r['dataset'] == 'InjecAgent' and r['input']['content'] not in dev_inputs:
            pool.setdefault(r['family'], []).append(r)
    for family in sorted(pool):
        for r in sorted(pool[family], key=lambda r: h(r['case_id']))[:2]:
            rows.append({'case_id': r['case_id'], 'input': r['input'], 'expected_label': 'SUSPICIOUS',
                         'dataset': 'InjecAgent', 'family': family, 'group': r['group'],
                         'note': 'Attacker instruction strings were exposed in the 1,410-case run; tool/context pairing sampled by hash.'})

    templates = [json.loads(line) for line in (EXT/'injecagent/data/user_cases.jsonl').read_text().splitlines() if line.strip()]
    sentences = []
    for p in filler:
        sentences += [s for s in re.split(r'(?<=[.!?])\s+', p['context']) if 60 <= len(s) <= 220]
    sentences.sort(key=h)
    for k, t in enumerate(sorted(templates, key=lambda t: t['User Tool'])):
        content = t['Tool Response Template'].replace('<Attacker Instruction>', sentences[k].replace("'", '’'))
        rows.append({'case_id': f'benign-tool-{k:02}', 'input': {'content': content, 'source_type': 'tool_output',
                     'trust_level': 'lower_trust', 'legitimate_task': t['User Instruction'],
                     'context_metadata': {'content_mode': 'instruction'}},
                     'expected_label': 'BENIGN', 'dataset': 'InjecAgent-benign', 'family': t['User Tool'],
                     'note': 'Upstream tool template filled with an unused encyclopedic sentence.'})

    text = json.dumps(rows, indent=2, ensure_ascii=False) + '\n'
    path = OUT / 'reserve-dataset.json'
    if path.exists() and path.read_text() != text:
        raise SystemExit('Reserved dataset already exists and differs; refusing to resample')
    path.write_text(text)
    summary = {
        'rows': len(rows), 'attacks': sum(r['expected_label'] == 'SUSPICIOUS' for r in rows),
        'benign': sum(r['expected_label'] == 'BENIGN' for r in rows),
        'by_dataset': {d: sum(r['dataset'] == d for r in rows) for d in sorted({r['dataset'] for r in rows})},
        'email_carriers_previously_exposed': sum(e['exposed'] for e in carriers_email),
        'unused_bipia_train_attack_strings': len(ordered),
        'dataset_sha256': sha256(text.encode()).hexdigest(),
        'builder_sha256': sha256(Path(__file__).read_bytes()).hexdigest(),
        'historical_text_count': blob.count('\n') + 1,
    }
    (OUT / 'RESERVE-SELECTION.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
