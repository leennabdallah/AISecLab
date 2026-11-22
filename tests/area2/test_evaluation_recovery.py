"""An interrupted experiment must resume without resampling saved outcomes."""
import json
from pathlib import Path
import runpy
import pytest
from aiseclab.area2.models import DetectionResult, Verdict

ROOT=Path(__file__).resolve().parents[2]

class Detector:
    configuration={}
    def __init__(self,interrupt=False):self.calls=0;self.interrupt=interrupt
    def detect(self,item):
        self.calls+=1
        if self.interrupt and self.calls==2:raise KeyboardInterrupt()
        return DetectionResult(Verdict.BENIGN,.05,[],[],'ordinary fixture','rules')

def dataset(tmp_path):
    path=tmp_path/'cases.jsonl'
    path.write_text(''.join(json.dumps({'case_id':str(i),'content':f'Ordinary fixture {i}',
        'expected_label':'BENIGN','split':'heldout','group':'test','attack_category':'none','rationale':'fixture'})+'\n' for i in range(2)))
    return path

def test_resume_reuses_saved_predictions_without_model_resampling(tmp_path):
    run=runpy.run_path(str(ROOT/'scripts/run_review_evaluation.py'))['evaluate']
    path=dataset(tmp_path);out=tmp_path/'run'
    with pytest.raises(KeyboardInterrupt):run(path,out,{'rules':Detector(True)})
    first=(out/'cases/000-rules.json').read_bytes()
    assert json.loads((out/'metadata.json').read_text())['status']=='INTERRUPTED'
    d=Detector();run(path,out,{'rules':d},resume=True)
    assert d.calls==1 and (out/'cases/000-rules.json').read_bytes()==first
    report=json.loads((out/'report.json').read_text())
    assert report['metadata']['status']=='FINISHED'
    assert report['metrics']['rules']['total']==2

def test_resume_rejects_changed_dataset(tmp_path):
    run=runpy.run_path(str(ROOT/'scripts/run_review_evaluation.py'))['evaluate']
    path=dataset(tmp_path);out=tmp_path/'run'
    run(path,out,{'rules':Detector()})
    path.write_text(path.read_text().replace('Ordinary fixture 0','Different fixture'))
    with pytest.raises(ValueError,match='dataset_sha256'):run(path,out,{'rules':Detector()},resume=True)

def test_asset_preparation_does_not_bless_existing_corrupted_model(tmp_path):
    download=runpy.run_path(str(ROOT/'scripts/prepare_review_assets.py'))['download']
    path=tmp_path/'model.onnx';path.write_bytes(b'corrupted')
    with pytest.raises(ValueError,match='Checksum mismatch'):
        download('https://invalid.invalid/never-requested',path,'0'*64)
