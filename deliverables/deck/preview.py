"""Approximate slide renderer for visual QA when LibreOffice/Keynote are unavailable.

Draws every shape fill, table and text box of a .pptx with the real Calibri/Cambria font metrics, wraps
text the way PowerPoint does (word wrap inside the box minus insets) and reports any text whose wrapped
height exceeds its box. Charts and media are drawn as labelled frames.

    .venv-present/bin/python deliverables/deck/preview.py deliverables/AISecLab-Areas-1-4.pptx deliverables/qa
"""
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.util import Emu

FONTS = '/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts/'
SCALE = 120  # px per inch
_cache = {}


def font(face, size_pt, bold=False, italic=False):
    head = (face or '').lower().startswith('cambria')
    name = ('Cambriab.ttf' if bold else 'Cambria.ttc') if head else \
           ('Calibriz.ttf' if bold and italic else 'Calibrib.ttf' if bold else 'Calibrii.ttf' if italic else 'Calibri.ttf')
    px = max(6, int(size_pt / 72 * SCALE))
    key = (name, px)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(FONTS + name, px)
    return _cache[key]


def px(v): return int(Emu(v).inches * SCALE)


def rgb(fill, default=None):
    try:
        if fill.type == 1:
            return '#' + str(fill.fore_color.rgb)
    except Exception:
        pass
    return default


def wrap(draw, text, f, width):
    lines = []
    for para in text.split('\n'):
        words, row = para.split(' '), ''
        for w in words:
            cand = (row + ' ' + w).strip()
            if draw.textlength(cand, font=f) <= width or not row:
                row = cand
            else:
                lines.append(row); row = w
        lines.append(row)
    return lines


def render(pptx_path, out_dir):
    prs = Presentation(pptx_path)
    W, H = px(prs.slide_width), px(prs.slide_height)
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    problems = []
    for n, slide in enumerate(prs.slides, 1):
        bg = '#0B1F33' if slide.slide_layout.name in ('TITLE', 'SECTION') else '#FFFFFF'
        img = Image.new('RGB', (W, H), bg)
        d = ImageDraw.Draw(img)
        shapes = list(slide.slide_layout.placeholders) * 0 + list(slide.shapes)
        for sh in shapes:
            x, y, w, h = px(sh.left or 0), px(sh.top or 0), px(sh.width or 0), px(sh.height or 0)
            if sh.shape_type == 3 or getattr(sh, 'has_chart', False) and sh.has_chart:
                d.rectangle((x, y, x + w, y + h), outline='#3A6EA5', width=2)
                d.text((x + 8, y + 8), 'CHART: ' + (sh.chart.chart_title.text_frame.text if sh.chart.has_title else ''), fill='#3A6EA5', font=font('Calibri', 12))
                continue
            if sh.shape_type in (16,) or sh.__class__.__name__ in ('Movie',):
                d.rectangle((x, y, x + w, y + h), outline='#E4572E', width=3)
                d.text((x + 10, y + 10), 'VIDEO', fill='#E4572E', font=font('Calibri', 20, True))
                continue
            try:
                fill = rgb(sh.fill)
            except Exception:
                fill = None
            if fill:
                if sh.shape_type == 1 and 'OVAL' in str(getattr(sh, 'auto_shape_type', '')):
                    d.ellipse((x, y, x + w, y + h), fill=fill)
                else:
                    d.rounded_rectangle((x, y, x + w, y + h), radius=10, fill=fill)
            if getattr(sh, 'has_table', False) and sh.has_table:
                tbl, cy = sh.table, y
                widths = [px(c.width) for c in tbl.columns]
                for r in tbl.rows:
                    rh = px(r.height); cx = x
                    for ci, cell in enumerate(r.cells):
                        cf = rgb(cell.fill, '#FFFFFF')
                        d.rectangle((cx, cy, cx + widths[ci], cy + rh), fill=cf, outline='#DDE3EA')
                        runs = [rn for p in cell.text_frame.paragraphs for rn in p.runs]
                        size = (runs[0].font.size.pt if runs and runs[0].font.size else 13)
                        f = font('Calibri', size, bool(runs and runs[0].font.bold))
                        lines = wrap(d, cell.text_frame.text, f, widths[ci] - 12)
                        need = len(lines) * f.size * 1.2 + 8
                        if need > rh + 2:
                            rh = int(need)
                        for li, line in enumerate(lines):
                            d.text((cx + 6, cy + 4 + li * f.size * 1.2), line, fill='#13233A' if cf != '#2E4A68' else '#FFFFFF', font=f)
                        cx += widths[ci]
                    cy += rh
                if cy > y + h + 4 and cy > H - 40:
                    problems.append(f'slide {n}: table runs to {cy / SCALE:.2f} in (slide height {H / SCALE:.2f})')
                continue
            if not getattr(sh, 'has_text_frame', False) or not sh.text_frame.text.strip():
                continue
            tf = sh.text_frame
            inset_l = px(tf.margin_left if tf.margin_left is not None else Emu(91440))
            inset_r = px(tf.margin_right if tf.margin_right is not None else Emu(91440))
            inset_t = px(tf.margin_top if tf.margin_top is not None else Emu(45720))
            ty, total = y + inset_t, 0
            for p in tf.paragraphs:
                text = ''.join(r.text for r in p.runs) or p.text
                r0 = p.runs[0] if p.runs else None
                size = (r0.font.size.pt if r0 is not None and r0.font.size else 18)
                bold = bool(r0 is not None and r0.font.bold)
                face = (r0.font.name if r0 is not None and r0.font.name else ('Cambria' if sh.is_placeholder and sh.placeholder_format.type == 1 else 'Calibri'))
                f = font(face, size, bold)
                color = '#FFFFFF' if bg != '#FFFFFF' and not fill else '#13233A'
                try:
                    if r0 is not None and r0.font.color and r0.font.color.type is not None and r0.font.color.rgb:
                        color = '#' + str(r0.font.color.rgb)
                except Exception:
                    pass
                lines = wrap(d, text, f, max(10, w - inset_l - inset_r))
                for line in lines:
                    d.text((x + inset_l, ty + total), line, fill=color, font=f)
                    total += f.size * 1.2
                total += 4
            if total + inset_t > h + 3:
                problems.append(f'slide {n}: text overflows its box by {(total + inset_t - h) / SCALE:.2f} in: "{tf.text[:60]}"')
        img.save(out / f'slide-{n:02d}.png')
    return problems


if __name__ == '__main__':
    probs = render(sys.argv[1], sys.argv[2])
    print('\n'.join(probs) if probs else 'no overflow detected')
