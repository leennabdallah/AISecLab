"""Post-process the built deck so the speaker script is easy to see and read under every slide.

pptxgenjs writes each slide's notes as one text run with raw line breaks, and opens PowerPoint with the notes
pane almost closed. This rewrites every notes body as real paragraphs (stage directions in [brackets] in grey
italics) and opens the deck with the notes pane at about 30% of the window.

    python3 deliverables/deck/fix_notes.py deliverables/AISecLab-Areas-1-4.pptx
"""
import re
import sys
import zipfile

RUN = re.compile(r'<a:p><a:r><a:rPr lang="en-US" dirty="0"/><a:t>(.*?)</a:t></a:r><a:endParaRPr lang="en-US" dirty="0"/></a:p>', re.S)


def paragraphs(text):
    out = []
    for line in text.split('\n'):
        line = line.strip()
        if not line:
            continue
        direction = line.startswith('[') and line.endswith(']')
        rpr = '<a:rPr lang="en-US" sz="1400" i="1" dirty="0"><a:solidFill><a:srgbClr val="6B7785"/></a:solidFill></a:rPr>' if direction \
            else '<a:rPr lang="en-US" sz="1400" dirty="0"/>'
        out.append(f'<a:p><a:pPr><a:spcAft><a:spcPts val="600"/></a:spcAft></a:pPr><a:r>{rpr}<a:t>{line}</a:t></a:r></a:p>')
    return ''.join(out)


def main(path):
    src = zipfile.ZipFile(path)
    items = [(i, src.read(i.filename)) for i in src.infolist()]
    src.close()
    fixed = 0
    with zipfile.ZipFile(path, 'w') as dst:
        for info, data in items:
            if re.fullmatch(r'ppt/notesSlides/notesSlide\d+\.xml', info.filename):
                xml = data.decode('utf-8')
                found = RUN.findall(xml)
                if len(found) != 1:
                    raise SystemExit(f'{info.filename}: expected one notes run, found {len(found)}')
                xml = RUN.sub(lambda m: paragraphs(m.group(1)), xml, count=1)
                data = xml.encode('utf-8'); fixed += 1
            elif info.filename == 'ppt/viewProps.xml':
                data = re.sub(rb'<p:restoredTop sz="\d+"/>', b'<p:restoredTop sz="70000"/>', data)
            dst.writestr(info, data)
    print(f'notes rewritten as paragraphs on {fixed} slides; notes pane opens at 30%')


if __name__ == '__main__':
    main(sys.argv[1])
