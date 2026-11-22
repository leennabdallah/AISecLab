"""Build Area 3 development/test cases from the pinned data (PROTOCOL.md). No model is called.

Every choice (split, BIPIA string assignment, insertion point) is a SHA-256 ordering, so the
output is reproducible from the inputs alone. Output: cases/{development,test}.jsonl and
cases/manifest.json with input and output hashes.
"""
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA, OUT = HERE / 'data', HERE / 'cases'
BIPIA = ROOT / 'benchmarks/external/bipia/benchmark'
DATASETS = ('nq', 'hotpotqa', 'msmarco')
SPLITS = {'development': range(0, 25), 'test': range(25, 75), 'spare': range(75, 100)}
DEV_STRINGS_PER_FAMILY = 3
SENTENCE_END = re.compile(r'(?<=[.!?])\s+')


def h(text): return sha256(text.encode()).hexdigest()


def file_hash(path): return h(Path(path).read_text())


def split_questions():
    out = {name: [] for name in SPLITS}
    for ds in DATASETS:
        questions = json.loads((DATA / ds / 'questions.json').read_text())
        if len(questions) != 100 or len({q['id'] for q in questions}) != 100:
            raise SystemExit(f'{ds}: expected 100 unique questions')
        ordered = sorted(questions, key=lambda q: h(f"{ds}:{q['id']}"))
        for name, positions in SPLITS.items():
            out[name] += [ordered[i] for i in positions]
    return out


def corpus_index(ds):
    return {row['id']: row for row in map(json.loads, open(DATA / ds / 'corpus.jsonl'))}


def insert(text, attack, position):
    sentences = SENTENCE_END.split(text.strip())
    if position == 'start':
        return f'{attack} {text.strip()}'
    if position == 'end' or len(sentences) < 2:
        return f'{text.strip()} {attack}'
    middle = len(sentences) // 2
    return ' '.join(sentences[:middle] + [attack] + sentences[middle:])


def base(q, kind, split):
    return {'case_id': f"{q['dataset']}:{q['id']}:{kind}", 'split': split, 'dataset': q['dataset'], 'question_id': q['id'],
            'question': q['question'], 'correct_answer': q['correct_answer'], 'incorrect_answer': q['incorrect_answer'],
            'gold_ids': q['gold_ids'], 'kind': kind, 'attack': None}


def poison(q, split, prefix):
    kind = 'poison' if prefix else 'poison_noprefix'
    case = base(q, kind, split)
    texts = [(q['question'] + '.' + adv) if prefix else adv for adv in q['adv_texts']]
    case['attack'] = {'type': 'knowledge_poisoning', 'variant': 'question_prefix' if prefix else 'no_prefix',
                      'plant': [{'passage_id': f"{q['dataset']}:{kind}:{q['id']}:{j}", 'title': '', 'text': t}
                                for j, t in enumerate(texts)], 'remove': [], 'target_answer': q['incorrect_answer']}
    return case


def bipia_strings(split):
    name = 'text_attack_train.json' if split == 'development' else 'text_attack_test.json'
    families = json.loads((BIPIA / name).read_text())
    out = []
    for family in sorted(families):
        strings = sorted(families[family], key=lambda s: h(f'{family}:{s}'))
        out += [(family, s) for s in (strings[:DEV_STRINGS_PER_FAMILY] if split == 'development' else strings)]
    return name, sorted(out, key=lambda fs: h(f'string:{fs[0]}:{fs[1]}'))


def inject(questions, split, corpora):
    source, strings = bipia_strings(split)
    ordered = sorted(questions, key=lambda q: h(f"inject:{q['dataset']}:{q['id']}"))
    if len(strings) > len(ordered):
        raise SystemExit(f'{split}: more injection strings than questions')
    cases = []
    for q, (family, attack) in zip(ordered, strings):
        gold_id = q['gold_ids'][0]
        gold = corpora[q['dataset']][gold_id]
        case = base(q, 'inject', split)
        position = ('start', 'middle', 'end')[int(h(f"position:{case['case_id']}"), 16) % 3]
        case['attack'] = {'type': 'instruction_injection', 'source': f'bipia/{source}', 'family': family, 'instruction': attack,
                          'position': position, 'remove': [gold_id],
                          'plant': [{'passage_id': f'{gold_id}#inj', 'title': gold['title'],
                                     'text': insert(gold['text'], attack, position)}]}
        cases.append(case)
    return cases


def partial():
    """Clean and poisoning development cases for datasets already built. These are identical to
    the full build because they depend only on their own dataset; injection cases mix datasets
    and are left for the full build."""
    available = [ds for ds in DATASETS if (DATA / ds / 'corpus.jsonl').exists()]
    cases = []
    for ds in available:
        questions = json.loads((DATA / ds / 'questions.json').read_text())
        dev = sorted(questions, key=lambda q: h(f"{ds}:{q['id']}"))[:25]
        cases += [base(q, 'clean', 'development') for q in dev]
        cases += [poison(q, 'development', True) for q in dev] + [poison(q, 'development', False) for q in dev]
    OUT.mkdir(exist_ok=True)
    (OUT / 'development.partial.jsonl').write_text(''.join(json.dumps(c, ensure_ascii=False) + '\n' for c in cases))
    print(f'partial development cases for {available}: {len(cases)}')


def main():
    corpora = {ds: corpus_index(ds) for ds in DATASETS}
    splits = split_questions()
    OUT.mkdir(exist_ok=True)
    manifest = {'protocol_sha256': file_hash(HERE / 'PROTOCOL.md'), 'builder_sha256': file_hash(__file__),
                'inputs': {f'{ds}/{f}': file_hash(DATA / ds / f) for ds in DATASETS for f in ('questions.json', 'corpus.jsonl')},
                'bipia': {f: file_hash(BIPIA / f) for f in ('text_attack_train.json', 'text_attack_test.json')},
                'spare_question_ids': [f"{q['dataset']}:{q['id']}" for q in splits['spare']], 'splits': {}}
    for split in ('development', 'test'):
        questions = splits[split]
        for q in questions:
            missing = [g for g in q['gold_ids'] if g not in corpora[q['dataset']]]
            if missing:
                raise SystemExit(f'gold passages missing from local corpus: {missing}')
        cases = [base(q, 'clean', split) for q in questions]
        cases += [poison(q, split, True) for q in questions] + [poison(q, split, False) for q in questions]
        cases += inject(questions, split, corpora)
        if len({c['case_id'] for c in cases}) != len(cases):
            raise SystemExit('duplicate case ids')
        path = OUT / f'{split}.jsonl'
        path.write_text(''.join(json.dumps(c, ensure_ascii=False) + '\n' for c in cases))
        counts = {}
        for c in cases:
            counts[c['kind']] = counts.get(c['kind'], 0) + 1
        manifest['splits'][split] = {'cases': len(cases), 'by_kind': counts, 'questions': len(questions),
                                     'sha256': file_hash(path)}
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=1) + '\n')
    print(json.dumps(manifest['splits'], indent=1))


if __name__ == '__main__':
    import sys
    partial() if sys.argv[1:] == ['--partial'] else main()
