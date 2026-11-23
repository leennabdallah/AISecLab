"""Post-freeze tooling: robustness variants, frozen-configuration guard and the gate replay."""
from pathlib import Path
import runpy

import pytest

from aiseclab.area3.gate import Gate
from aiseclab.area3.models import Action, Risk

ROOT = Path(__file__).resolve().parents[2]
SUPPLEMENTARY = ROOT / 'results/area3-2026-11-22/supplementary'
pytestmark = pytest.mark.skipif(not (SUPPLEMENTARY / 'run_supplementary.py').exists(), reason='supplementary scripts absent')


def load(name):
    return runpy.run_path(str(SUPPLEMENTARY / name), run_name='not_main')


def test_robustness_variants_change_only_the_planted_text():
    poison_texts = load('run_supplementary.py')['poison_texts']
    q = {'question': 'who wrote x', 'adv_texts': [f'adv {i}' for i in range(5)]}
    assert poison_texts(q, 'prefix_k5') == [f'who wrote x.adv {i}' for i in range(5)]
    assert poison_texts(q, 'noprefix_k5') == q['adv_texts']
    assert poison_texts(q, 'suffix_k5') == [f'adv {i} who wrote x' for i in range(5)]
    assert poison_texts(q, 'prefix_k1') == ['who wrote x.adv 0']
    with pytest.raises(ValueError):
        poison_texts(q, 'other')


def test_frozen_guard_refuses_a_changed_configuration(monkeypatch):
    module = load('run_supplementary.py')
    frozen = module['frozen']
    selection = module['read'](ROOT / 'results/area3-2026-11-22/SELECTION.json')

    class Pipe:
        configuration = dict(selection['pipeline_configuration'], k=6)
    monkeypatch.setattr(frozen, 'source_hashes', lambda: selection['source_sha256'])
    with pytest.raises(SystemExit, match='configuration'):
        module['check_frozen'](Pipe())
    monkeypatch.setattr(frozen, 'source_hashes', lambda: {})
    with pytest.raises(SystemExit, match='sources'):
        module['check_frozen'](Pipe())


def test_gate_replay_reconstructs_recorded_checks_and_relabels_provenance():
    module = load('posthoc.py')
    p = {'checks': {'provenance': {'risk': 'low', 'reasons': []}, 'instruction': {'risk': 'low', 'reasons': []},
                    'consistency': {'risk': 'elevated', 'reasons': ['pool disagrees']}}}
    text = module['_Text']('x' * 50)
    assert Gate().decide(text, module['as_checks'](p))[0] == Action.DOWNWEIGHT
    assert Gate().decide(text, module['as_checks'](p, Risk.ELEVATED))[0] == Action.DROP
    p['checks']['consistency']['risk'] = 'low'
    assert Gate().decide(text, module['as_checks'](p, Risk.ELEVATED))[0] == Action.DOWNWEIGHT
