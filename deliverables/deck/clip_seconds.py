"""Write deck/clip-seconds.json: the length of every demo clip in deliverables/demos (read by build_deck.js).

    .venv-present/bin/python deliverables/deck/clip_seconds.py
"""
import json
from pathlib import Path
import re
import subprocess

import imageio_ffmpeg

DEMOS = Path(__file__).resolve().parents[1] / 'demos'
out = {}
for f in sorted(DEMOS.glob('*.mp4')):
    info = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-i', str(f)], capture_output=True, text=True).stderr
    h, m, sec = re.search(r'Duration: (\d+):(\d+):([\d.]+)', info).groups()
    out[f.stem] = round(int(h) * 3600 + int(m) * 60 + float(sec))
(Path(__file__).parent / 'clip-seconds.json').write_text(json.dumps(out, indent=1) + '\n')
print(out)
