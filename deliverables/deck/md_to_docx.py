"""Convert the project's Markdown reports to Word (.docx) with python-docx.

Handles: headings (# title, ##, ###, ####), paragraphs with **bold**, *italic*, `code` and [links](url),
bullet and numbered lists (one nesting level), pipe tables, fenced code blocks, block quotes, --- rules,
figures `![caption](relative/path.png)` (path relative to the Markdown file; caption printed below), and
`<!-- pagebreak -->`.

    .venv-present/bin/python deliverables/deck/md_to_docx.py in.md out.docx [--image path --after "heading text"]
"""
from pathlib import Path
import re
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

INK, NAVY, SLATE, TEAL = RGBColor(0x13, 0x23, 0x3A), RGBColor(0x0B, 0x1F, 0x33), RGBColor(0x2E, 0x4A, 0x68), RGBColor(0x17, 0xA3, 0x98)
INLINE = re.compile(r'(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|`[^`]+`|\[[^\]]+\]\([^)]+\))')


def shade(cell, hex_fill):
    tc = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear'); shd.set(qn('w:color'), 'auto'); shd.set(qn('w:fill'), hex_fill)
    tc.append(shd)


def add_runs(par, text, size=None, color=None, bold=False):
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith('**') and part.endswith('**'):
            r = par.add_run(part[2:-2]); r.bold = True
        elif part.startswith('`') and part.endswith('`'):
            r = par.add_run(part[1:-1]); r.font.name = 'Consolas'; r.font.size = Pt((size or 11) - 1)
            r.font.color.rgb = SLATE
        elif part.startswith('[') and '](' in part:
            label, url = part[1:].split('](', 1)
            r = par.add_run(label); r.font.color.rgb = RGBColor(0x3A, 0x6E, 0xA5); r.underline = True
        elif part.startswith('*') and part.endswith('*') and len(part) > 2:
            r = par.add_run(part[1:-1]); r.italic = True
        else:
            r = par.add_run(part)
        if size:
            r.font.size = Pt(size)
        if color is not None and not r.font.color.rgb:
            r.font.color.rgb = color
        if bold:
            r.bold = True


def setup(doc):
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    for m in ('left_margin', 'right_margin', 'top_margin', 'bottom_margin'):
        setattr(sec, m, Inches(1))
    st = doc.styles['Normal']
    st.font.name = 'Calibri'; st.font.size = Pt(11); st.font.color.rgb = INK
    st.paragraph_format.space_after = Pt(6); st.paragraph_format.line_spacing = 1.12
    for name, size, color in (('Title', 26, NAVY), ('Heading 1', 18, NAVY), ('Heading 2', 14, NAVY), ('Heading 3', 12, SLATE), ('Heading 4', 11, SLATE)):
        s = doc.styles[name]
        s.font.name = 'Cambria'; s.font.size = Pt(size); s.font.bold = True; s.font.color.rgb = color
        rpr = s.element.get_or_add_rPr()
        fonts = rpr.find(qn('w:rFonts'))
        if fonts is None:
            fonts = OxmlElement('w:rFonts'); rpr.append(fonts)
        for a in ('w:ascii', 'w:hAnsi', 'w:eastAsia', 'w:cs'):
            fonts.set(qn(a), 'Cambria')
        s.paragraph_format.space_before = Pt(14 if name != 'Title' else 0)
        s.paragraph_format.space_after = Pt(6); s.paragraph_format.keep_with_next = True


def table(doc, rows):
    cells = [[c.strip() for c in r.strip().strip('|').split('|')] for r in rows]
    cells = [r for r in cells if not all(re.fullmatch(r':?-{2,}:?', c) for c in r)]
    n = max(len(r) for r in cells)
    t = doc.add_table(rows=len(cells), cols=n)
    t.style = 'Table Grid'; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, r in enumerate(cells):
        for j in range(n):
            cell = t.cell(i, j)
            cell.paragraphs[0].text = ''
            add_runs(cell.paragraphs[0], r[j] if j < len(r) else '', size=9.5, bold=(i == 0),
                     color=RGBColor(0xFF, 0xFF, 0xFF) if i == 0 else None)
            cell.paragraphs[0].paragraph_format.space_after = Pt(0)
            if i == 0:
                shade(cell, '2E4A68')
            elif i % 2 == 0:
                shade(cell, 'F4F6F9')
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def convert(md_path, out_path, image=None, image_after=None):
    doc = Document()
    setup(doc)
    lines = open(md_path, encoding='utf-8').read().split('\n')
    base = Path(md_path).resolve().parent
    i, title_done = 0, False
    while i < len(lines):
        line = lines[i]
        if line.strip() == '<!-- pagebreak -->':
            doc.add_page_break(); i += 1
            continue
        fig = re.match(r'^!\[(.*)\]\((.+)\)\s*$', line.strip())
        if fig:
            doc.add_picture(str(base / fig.group(2)), width=Inches(6.4))
            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            doc.paragraphs[-1].paragraph_format.keep_with_next = True
            cap = doc.add_paragraph(); add_runs(cap, fig.group(1), size=9.5, color=SLATE)
            cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for r in cap.runs:
                r.italic = True
            i += 1
            continue
        if line.startswith('```'):
            block = []
            i += 1
            while i < len(lines) and not lines[i].startswith('```'):
                block.append(lines[i]); i += 1
            p = doc.add_paragraph()
            r = p.add_run('\n'.join(block)); r.font.name = 'Consolas'; r.font.size = Pt(8.5); r.font.color.rgb = SLATE
            p.paragraph_format.left_indent = Inches(0.2)
            shade_par = p._p.get_or_add_pPr(); shd = OxmlElement('w:shd')
            shd.set(qn('w:val'), 'clear'); shd.set(qn('w:fill'), 'F4F6F9'); shade_par.append(shd)
            i += 1
            continue
        if line.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                rows.append(lines[i]); i += 1
            table(doc, rows)
            continue
        m = re.match(r'^(#{1,4}) (.*)', line)
        if m:
            level, text = len(m.group(1)), m.group(2).strip()
            if level == 1 and not title_done:
                doc.add_paragraph(text, style='Title'); title_done = True
            else:
                h = doc.add_heading(level=min(level if title_done else level, 4) - (0 if level > 1 else 0) or 1)
                add_runs(h, text)
            if image and image_after and text.startswith(image_after):
                doc.add_picture(image, width=Inches(6.0))
                doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            i += 1
            continue
        if re.match(r'^\s*---\s*$', line) or not line.strip():
            i += 1
            continue
        m = re.match(r'^(\s*)([-*]|\d+\.) (.*)', line)
        if m:
            indent, marker, text = len(m.group(1)), m.group(2), m.group(3)
            while i + 1 < len(lines) and lines[i + 1].startswith('  ') and not re.match(r'^\s*([-*]|\d+\.) ', lines[i + 1]) and lines[i + 1].strip():
                text += ' ' + lines[i + 1].strip(); i += 1
            if marker[0].isdigit():   # literal numbers: Word's List Number style would continue across lists
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Inches(0.3 + 0.25 * (indent >= 2))
                p.paragraph_format.first_line_indent = Inches(-0.25)
                add_runs(p, marker + '  ' + text)
            else:
                p = doc.add_paragraph(style='List Bullet 2' if indent >= 2 else 'List Bullet')
                add_runs(p, text)
            p.paragraph_format.space_after = Pt(2)
            i += 1
            continue
        if line.startswith('>'):
            text = line.lstrip('> ').strip()
            while i + 1 < len(lines) and lines[i + 1].startswith('>'):
                text += ' ' + lines[i + 1].lstrip('> ').strip(); i += 1
            p = doc.add_paragraph(); add_runs(p, text, color=SLATE)
            p.paragraph_format.left_indent = Inches(0.3)
            i += 1
            continue
        text = line.strip()
        while i + 1 < len(lines) and lines[i + 1].strip() and not lines[i + 1].startswith('**') and not re.match(r'^(#|\||```|>|\s*([-*]|\d+\.) |\s*---\s*$)', lines[i + 1]):
            text += ' ' + lines[i + 1].strip(); i += 1
        p = doc.add_paragraph(); add_runs(p, text)
        i += 1
    doc.save(out_path)
    print('wrote', out_path)


if __name__ == '__main__':
    args = sys.argv[1:]
    img = after = None
    if '--image' in args:
        k = args.index('--image'); img = args[k + 1]; after = args[args.index('--after') + 1]
    convert(args[0], args[1], img, after)
