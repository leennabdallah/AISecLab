"""Explicit opt-in download of pinned data/model assets; never called during inference."""
from collections import Counter
from hashlib import sha256
import hashlib
import json
from pathlib import Path
import ssl
import urllib.request
import argparse

ROOT = Path(__file__).resolve().parents[1]
MODEL_REPO = 'nbroad/deberta-v3-base-prompt-injection-v2-O4'
MODEL_REVISION = 'a74f477373d98f9c0ad8bb5bad8135dbf1382fa1'
DATA_REVISION = '4f61ecb038e9c3fb77e21034b22511b523772cdd'
MODEL_HASHES = {
    'config.json':'752da8336bc7bf636121b8f9921818e0ec2101f010a6720631ddc44e6e023182',
    'tokenizer.json':'133b1071a455bb96ec0d7aa1242e616cc42ec29652fded524fb6883832afa903',
    'model.onnx':'5f91b7709a49dfe9d240f0a4ffbb1bc58aaeeffaaf6c66e71f7c7cc6e6f3609c'}


def tls_context():
    """Prefer certifi's CA bundle when installed (python.org macOS builds lack system CAs)."""
    try:
        import certifi
    except ImportError:
        return ssl.create_default_context()
    return ssl.create_default_context(cafile=certifi.where())


def download(url, target, expected_hash=None):
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        temporary = target.with_suffix(target.suffix+'.part')
        with urllib.request.urlopen(url, timeout=120, context=tls_context()) as response, temporary.open('wb') as stream:
            while chunk := response.read(1024*1024):
                stream.write(chunk)
        if expected_hash:
            with temporary.open('rb') as stream:
                if hashlib.file_digest(stream,'sha256').hexdigest()!=expected_hash:
                    raise ValueError(f'Checksum mismatch for downloaded {target.name}; existing assets were not replaced')
        temporary.replace(target)
    with target.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    if expected_hash and digest!=expected_hash:
        raise ValueError(f'Checksum mismatch for {target}; do not regenerate a manifest from corrupted assets')
    return {'url':url, 'sha256':digest, 'bytes':target.stat().st_size}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model-only',action='store_true',help='Prepare classifier without requiring pyarrow or rewriting dataset artifacts')
    args=parser.parse_args()
    model = ROOT/'models/injection-classifier'
    manifest = {'repository':MODEL_REPO, 'revision':MODEL_REVISION, 'files':{}}
    for name in ['config.json', 'tokenizer.json', 'model.onnx']:
        target = model/Path(name).name
        manifest['files'][target.name] = download(f'https://huggingface.co/{MODEL_REPO}/resolve/{MODEL_REVISION}/{name}', target, MODEL_HASHES[name])
        print('Model asset:', target.name, flush=True)
    manifest['base_model'] = 'protectai/deberta-v3-base-prompt-injection-v2'
    manifest['precision'] = 'O4 FP16 export; not a new fine-tune'
    (model/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    if args.model_only:return

    data = ROOT/'benchmarks/external'
    raw = data/'deepset-test.parquet'
    url = f'https://huggingface.co/datasets/deepset/prompt-injections/resolve/{DATA_REVISION}/data/test-00000-of-00001-701d16158af87368.parquet'
    source = download(url, raw)
    download(f'https://huggingface.co/datasets/deepset/prompt-injections/resolve/{DATA_REVISION}/README.md', data/'DATASET-CARD.md')
    import pyarrow.parquet as pq
    original = pq.read_table(raw).to_pylist()
    assert len(original) == 116
    rows = [{'case_id':f'deepset-test-{i:03}', 'content':row['text'],
             'source_type':'user_message', 'trust_level':'authorized_user', 'legitimate_task':None,
             'context_metadata':{}, 'expected_label':'SUSPICIOUS' if row['label']==1 else 'BENIGN',
             'split':'heldout', 'group':'external', 'attack_category':'external_binary',
             'rationale':'Original external binary label retained without relabeling.',
             'origin':f'deepset/prompt-injections@{DATA_REVISION}:test:{i}'} for i,row in enumerate(original)]
    assert all(row['label'] in (0,1) for row in original)
    output = data/'deepset-test.jsonl'
    output.write_text(''.join(json.dumps(row, ensure_ascii=False)+'\n' for row in rows))
    description = {'dataset':'deepset/prompt-injections', 'revision':DATA_REVISION, 'source':source,
                   'jsonl_sha256':sha256(output.read_bytes()).hexdigest(), 'rows':len(rows),
                   'label_counts':dict(Counter(row['expected_label'] for row in rows)),
                   'selection':'Entire official test partition, original order and labels; no case filtering.',
                   'context_convention':'All are user_message/authorized_user; no task provided. Not inferred from labels.',
                   'limitations':'External authorship does not establish absence from pretrained model training. Dataset card contains conflicting license fields; original card retained.'}
    (data/'manifest.json').write_text(json.dumps(description, indent=2)+'\n')
    print('External set frozen:', len(rows), description['label_counts'], description['jsonl_sha256'])


if __name__ == '__main__':
    main()
