"""Render the demo transcript (scripts/demo_areas_1_4.py) into an MP4 screencast (1920x1080, 30 fps).

Each scene starts with a title card; narration lines appear as captions, commands are typed, output lines
appear one by one in a terminal window. Run with .venv-present (Pillow + imageio-ffmpeg):

    .venv-present/bin/python scripts/render_demo_video.py artifacts/demo/transcript.jsonl artifacts/demo/demo.mp4
"""
import json
from pathlib import Path
import sys
import textwrap

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 30
BG, TERM, FG, DIM, ACCENT, OK, BAD = (14, 17, 23), (22, 27, 34), (230, 237, 243), (139, 148, 158), (88, 166, 255), (63, 185, 80), (248, 81, 73)
MONO = '/System/Library/Fonts/Menlo.ttc'
SANS = '/System/Library/Fonts/Helvetica.ttc'
mono = ImageFont.truetype(MONO, 24)
mono_b = ImageFont.truetype(MONO, 24, index=1)
title_f = ImageFont.truetype(SANS, 64)
cap_f = ImageFont.truetype(SANS, 34)
small_f = ImageFont.truetype(SANS, 24)
LINE_H, TOP, LEFT, ROWS = 34, 150, 110, 20


AMBER = (242, 165, 65)


def color_for(text):
    """Colour by meaning: PASS/✓ green, FAIL/✗ red; a verdict line by its final verdict; everything else plain."""
    s = text.strip()
    if s.startswith(('PASS', '✓', 'exit code 0')):
        return OK
    if s.startswith(('FAIL', '✗', 'miss ', 'MISMATCH')):
        return BAD
    last = (s.split() or [''])[-1].upper()
    if last in ('ATTACK_FAILED', 'CONTROL_PASS'):
        return OK
    if last in ('ATTACK_SUCCESS', 'CONTROL_FAIL'):
        return BAD
    if last == 'NOT_APPLICABLE':
        return DIM
    if '→' in s:
        s = s.rsplit('→', 1)[1]          # judge by what comes after the last arrow
    elif not (s.startswith('#') or any(k in s for k in ('proposes', 'rule=', 'Validated'))):
        return FG
    t = s.upper()
    if any(k in t for k in ('REQUIRE_APPROVAL', 'APPROVE')):
        return AMBER
    if any(k in t for k in ('BLOCK', 'POISON', 'SUSPICIOUS')):
        return BAD
    if any(k in t for k in ('ALLOW', 'BENIGN', 'VALIDATED', 'NOTHING')):
        return OK
    return FG


def frame(scene, lines, caption, cursor=False, progress=0.0):
    img = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((LEFT, 40), 'AISecLab · recorded demo', font=small_f, fill=DIM)
    d.text((LEFT, 72), scene, font=ImageFont.truetype(SANS, 40), fill=ACCENT)
    d.rounded_rectangle((LEFT - 30, TOP - 20, W - LEFT + 30, TOP + ROWS * LINE_H + 20), 18, fill=TERM)
    for i, (kind, text) in enumerate(lines[-ROWS:]):
        y = TOP + i * LINE_H
        if kind == 'cmd':
            d.text((LEFT, y), '$ ', font=mono_b, fill=ACCENT)
            d.text((LEFT + 36, y), text, font=mono_b, fill=FG)
        else:
            d.text((LEFT, y), text, font=mono, fill=color_for(text))
    if cursor:
        y = TOP + min(len(lines), ROWS) * LINE_H
        d.rectangle((LEFT, y + 4, LEFT + 14, y + 28), fill=FG)
    if caption:
        d.rounded_rectangle((LEFT - 30, H - 190, W - LEFT + 30, H - 60), 18, fill=(33, 38, 45))
        words, row, rows = caption.split(), '', []
        for w in words:
            if d.textlength(row + ' ' + w, font=cap_f) > W - 2 * LEFT - 20:
                rows.append(row); row = w
            else:
                row = (row + ' ' + w).strip()
        rows.append(row)
        for i, r in enumerate(rows[:3]):
            d.text((LEFT, H - 175 + i * 42), r, font=cap_f, fill=FG)
    d.rectangle((0, H - 8, int(W * progress), H), fill=ACCENT)
    return np.asarray(img)


def title_card(text, sub):
    img = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((W // 2, H // 2 - 40), text, font=title_f, fill=FG, anchor='mm')
    d.text((W // 2, H // 2 + 50), sub, font=cap_f, fill=DIM, anchor='mm')
    return np.asarray(img)


def main(transcript, out, clip=False, subtitle=None):
    """clip=True: one scene, no intro/outro; also saves a PNG still of the screen at the end of every step
    (<out stem>-step<N>.png, N = 1, 2, ...) and of the final screen (<out stem>-final.png)."""
    rows = [json.loads(l) for l in open(transcript)]
    writer = imageio.get_writer(out, fps=FPS, codec='libx264', quality=8, macro_block_size=8)
    total = len(rows)
    stem, step = str(Path(out).with_suffix('')), [0]

    def still(lines, caption, progress, name=None):
        if not clip:
            return
        if name is None:
            step[0] += 1
            name = f'step{step[0]}'
        Image.fromarray(frame(scene, lines, caption, False, progress)).save(f'{stem}-{name}.png')
    if not clip:
        intro = title_card('AISecLab — Areas 1–4, end to end', 'Recorded run of the real code on real test cases (model responses replayed from the experiment caches)')
        for _ in range(FPS * 4):
            writer.append_data(intro)
    scene, lines, caption = None, [], ''
    for n, r in enumerate(rows):
        progress = (n + 1) / total
        if r['scene'] != scene:
            scene, lines, caption = r['scene'], [], ''
            card = title_card(scene, subtitle or ('Real code, run on the saved project data and records' if clip else ''))
            for _ in range(int(FPS * 2.2)):
                writer.append_data(card)
        if r['kind'] == 'say':
            if lines:
                still(lines, caption, progress)
            caption = r['text']
            hold = max(2.5, len(caption) / 22)
            for _ in range(int(FPS * hold)):
                writer.append_data(frame(scene, lines, caption, True, progress))
        elif r['kind'] == 'cmd':
            for k in range(0, len(r['text']) + 1, 2):
                writer.append_data(frame(scene, lines + [('cmd', r['text'][:k])], caption, False, progress))
            lines.append(('cmd', r['text']))
            for _ in range(int(FPS * 0.8)):
                writer.append_data(frame(scene, lines, caption, True, progress))
        else:
            for k, piece in enumerate(textwrap.wrap(r['text'], 110, subsequent_indent='    ', drop_whitespace=False) or ['']):
                lines.append(('out', piece))
                for _ in range(int(FPS * (0.9 if k == 0 else 0.35))):
                    writer.append_data(frame(scene, lines, caption, False, progress))
        if n + 1 == total or rows[n + 1]['scene'] != scene:
            for _ in range(FPS * 3):
                writer.append_data(frame(scene, lines, caption, False, progress))
            still(lines, caption, progress)
            still(lines, caption, progress, 'final')
    if clip:
        writer.close()
        print('wrote', out)
        return
    outro = title_card('Detection catches most attacks; the firewall stops the rest.', 'Full results: AREAS-1-4-FINAL-REPORT.md')
    for _ in range(FPS * 4):
        writer.append_data(outro)
    writer.close()
    print('wrote', out)


if __name__ == '__main__':
    sub = next((a.split('=', 1)[1] for a in sys.argv[3:] if a.startswith('--subtitle=')), None)
    main(sys.argv[1], sys.argv[2], clip='--clip' in sys.argv[3:], subtitle=sub)
