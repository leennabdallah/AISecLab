"""Pack the per-case run records (gitignored, ~200 MB of JSON) into small deterministic xz archives.

    pack    write evidence/<name>.tar.xz and evidence/MANIFEST.json (refuses to change an existing archive)
    verify  check every archive against MANIFEST.json and every member against the working tree, if present
    unpack  restore the records into place (refuses to overwrite a differing file)

Members are sorted, with zeroed owner and time fields, so the same records give the same bytes.
"""
import argparse
from hashlib import sha256
import io
import json
import lzma
from pathlib import Path
import sys
import tarfile

AREA3 = Path(__file__).resolve().parents[1]
OUT = AREA3 / 'evidence'
GROUPS = {
    'test-v6': ['runs/test/v6'],
    'development-v6': ['runs/development/v6'],
    'development-v1-v5-and-smoke': ['runs/development/v1', 'runs/development/v2', 'runs/development/v3',
                                    'runs/development/v4', 'runs/development/v5', 'runs/development/smoke'],
    'supplementary': ['supplementary/runs'],
}


def members(paths):
    files = []
    for rel in paths:
        root = AREA3 / rel
        if root.exists():
            files += [p for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    return sorted(files, key=lambda p: str(p.relative_to(AREA3)))


def archive_bytes(files):
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode='w', format=tarfile.PAX_FORMAT) as tar:
        for path in files:
            data = path.read_bytes()
            info = tarfile.TarInfo(str(path.relative_to(AREA3)))
            info.size, info.mtime, info.mode, info.uid, info.gid, info.uname, info.gname = len(data), 0, 0o644, 0, 0, '', ''
            tar.addfile(info, io.BytesIO(data))
    return lzma.compress(raw.getvalue(), preset=6)


def pack(_args):
    OUT.mkdir(exist_ok=True)
    manifest_path = OUT / 'MANIFEST.json'
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    for name, paths in GROUPS.items():
        files = members(paths)
        if not files:
            continue
        data = archive_bytes(files)
        target = OUT / f'{name}.tar.xz'
        if target.exists() and target.read_bytes() != data:
            raise SystemExit(f'{target.name} exists with different content; refusing to overwrite evidence')
        target.write_bytes(data)
        manifest[name] = {'archive_sha256': sha256(data).hexdigest(), 'bytes': len(data), 'files': len(files),
                          'source_bytes': sum(p.stat().st_size for p in files),
                          'members_sha256': {str(p.relative_to(AREA3)): sha256(p.read_bytes()).hexdigest() for p in files}}
        print(f'{target.name}: {len(files)} files, {sum(p.stat().st_size for p in files) / 1e6:.1f} MB -> {len(data) / 1e6:.2f} MB')
    manifest_path.write_text(json.dumps(manifest, indent=1, sort_keys=True) + '\n')


def verify(_args):
    manifest = json.loads((OUT / 'MANIFEST.json').read_text())
    bad = 0
    for name, entry in manifest.items():
        data = (OUT / f'{name}.tar.xz').read_bytes()
        if sha256(data).hexdigest() != entry['archive_sha256']:
            print('ARCHIVE HASH MISMATCH', name); bad += 1; continue
        with tarfile.open(fileobj=io.BytesIO(lzma.decompress(data))) as tar:
            for member in tar.getmembers():
                content = tar.extractfile(member).read()
                if sha256(content).hexdigest() != entry['members_sha256'].get(member.name):
                    print('MEMBER MISMATCH', member.name); bad += 1
                local = AREA3 / member.name
                if local.exists() and local.read_bytes() != content:
                    print('WORKING TREE DIFFERS', member.name); bad += 1
        print(f'{name}: {entry["files"]} files verified')
    sys.exit(1 if bad else 0)


def unpack(_args):
    manifest = json.loads((OUT / 'MANIFEST.json').read_text())
    for name in manifest:
        with tarfile.open(fileobj=io.BytesIO(lzma.decompress((OUT / f'{name}.tar.xz').read_bytes()))) as tar:
            for member in tar.getmembers():
                target = (AREA3 / member.name).resolve()
                if AREA3.resolve() not in target.parents:
                    raise SystemExit(f'unsafe member path {member.name}')
                content = tar.extractfile(member).read()
                if target.exists():
                    if target.read_bytes() != content:
                        raise SystemExit(f'{member.name} exists with different content; not overwritten')
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
        print(f'{name}: unpacked')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['pack', 'verify', 'unpack'])
    {'pack': pack, 'verify': verify, 'unpack': unpack}[parser.parse_args().stage](None)


if __name__ == '__main__':
    main()
