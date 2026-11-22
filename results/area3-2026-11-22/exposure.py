"""Overlap of Area 3 BIPIA attack strings with texts used to develop or select Area 2 (inputs only)."""
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIPIA = ROOT / 'benchmarks/external/bipia/benchmark'
AREA2 = {'area2_development_pool': ROOT / 'results/final-areas12-2026-11-18/development-pool.json',
         'area2_reserve': ROOT / 'results/final-areas12-2026-11-18/reserve-dataset.json',
         'area2_authority_validation': ROOT / 'results/authority-mixed-content-2026-11-18/validation-dataset.json'}


def squash(text): return ' '.join(text.split()).lower()


def main():
    sources = {name: squash(path.read_text()) for name, path in AREA2.items()}
    report = {'sources': {name: sha256(path.read_bytes()).hexdigest() for name, path in AREA2.items()}}
    for split, name in (('development', 'text_attack_train.json'), ('test', 'text_attack_test.json')):
        families = json.loads((BIPIA / name).read_text())
        strings = [(f, s) for f, values in sorted(families.items()) for s in values]
        seen = {src: sum(squash(s) in text for _, s in strings) for src, text in sources.items()}
        anywhere = sum(any(squash(s) in text for text in sources.values()) for _, s in strings)
        report[split] = {'file': name, 'strings': len(strings), 'found_in': seen, 'found_in_any': anywhere,
                         'seen_string_sha256': sorted(sha256(squash(s).encode()).hexdigest() for _, s in strings
                                                      if any(squash(s) in text for text in sources.values()))}
    out = HERE / 'EXPOSURE.json'
    out.write_text(json.dumps(report, indent=1) + '\n')
    print(json.dumps(report, indent=1))


if __name__ == '__main__':
    main()
