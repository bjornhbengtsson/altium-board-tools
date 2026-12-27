"""Turn Altium's Smart PDF of the project into the repo's schematic pictures.

In Altium: File > Smart PDF > Current Project > Finish (writes "<project>.pdf" in the project folder). Then:
    python pcb/sch_images.py [smart.pdf] [name of the schematic-only pdf]
From boardtools.toml: smart_pdf (the input), sheets (names in sheet order), screenshots_dir and sheet_picture
(the file name pattern). Writes one picture per schematic sheet (250 dpi, white border trimmed) and a PDF with
the schematic pages only, in sheet order (default name schematic.pdf). PCB pages in the PDF are skipped.
"""
import os, sys
import pymupdf
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import boardconfig
try:
    CFG = boardconfig.load()
    SRC = sys.argv[1] if len(sys.argv) > 1 else str(CFG.need('smart_pdf'))
    OUT = str(CFG.path('screenshots_dir')); SHEETS = CFG.sheets()
except boardconfig.ConfigError as e: sys.exit('sch_images: %s' % e)
PDF_NAME = sys.argv[2] if len(sys.argv) > 2 else 'schematic.pdf'
if not SHEETS: sys.exit('sch_images: no sheets: ' + CFG.hint('sheets'))
os.makedirs(OUT, exist_ok=True)

doc = pymupdf.open(SRC); found = {}
for i, page in enumerate(doc):
    text = page.get_text()
    for name in sorted(SHEETS, key=len, reverse=True):          # longest first: "DebugBoard" is a prefix of the others
        if name + '.SchDoc' in text:
            found.setdefault(name, i); break
missing = [s for s in SHEETS if s not in found]
if missing: sys.exit('sheets not found in the PDF: %s' % missing)
out = pymupdf.open()
for n, name in enumerate(SHEETS, 1):
    page = doc[found[name]]
    pix = page.get_pixmap(dpi=250, alpha=False)
    import numpy as np
    a = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3)
    ink = (a < 245).any(axis=2); ys, xs = np.nonzero(ink)
    x0, y0, x1, y1 = max(xs.min() - 12, 0), max(ys.min() - 12, 0), min(xs.max() + 12, pix.width), min(ys.max() + 12, pix.height)
    k = 72 / 250.0
    clip = pymupdf.Rect(page.rect.x0 + x0 * k, page.rect.y0 + y0 * k, page.rect.x0 + x1 * k, page.rect.y0 + y1 * k)
    path = str(CFG.sheet_picture(n, name))
    page.get_pixmap(dpi=250, clip=clip, alpha=False).save(path)
    out.insert_pdf(doc, from_page=found[name], to_page=found[name])
    print('sheet', n, name, 'page', found[name] + 1, '->', os.path.basename(path))
out.save(os.path.join(OUT, PDF_NAME), garbage=3, deflate=True)
print('wrote', PDF_NAME, 'with', len(SHEETS), 'pages')
