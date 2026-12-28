"""Structural checks plus optional exact 144 dpi comparison. No original papers required in Git."""
import hashlib
import json
from pathlib import Path

import fitz
from excerpts import BRAND, ensure, normal
from typeset import W, H, L, w, mm

LABELS = ('Conclusion','Application Conditions','Derivation','Example','Answer')


def check(data, count, preview=None, compare=None):
    if preview:
        preview.mkdir(parents=True, exist_ok=True)
    expected = None
    if compare:
        if compare.suffix.lower() == '.json':
            expected = json.loads(compare.read_text(encoding='utf-8'))['sha256_rgb_144dpi']
        else:
            with fitz.open(compare) as baseline:
                expected = [digest(page) for page in baseline]
        ensure(len(expected) == count, 'Baseline length differs')
    with fitz.open(stream=data, filetype='pdf') as doc:
        ensure(len(doc) == count and len([e for e in doc.get_toc() if e[0]==2]) == count,
               'Page or bookmark count mismatch')
        for i, page in enumerate(doc):
            tag = f'Page {i+1}: '
            ensure(abs(page.rect.width-W)<.01 and abs(page.rect.height-H)<.01, tag+'A4 expected')
            spans = [s for b in page.get_text('dict',flags=fitz.TEXTFLAGS_TEXT)['blocks']
                     for row in b.get('lines',[]) for s in row['spans']]
            labels = [s for s in spans if s['text'] in LABELS and 'STIXGeneral-Bold' in s['font']]
            labels.sort(key=lambda s:s['origin'][1])
            ensure(tuple(s['text'] for s in labels)==LABELS, tag+'section order')
            ensure(all(abs(s['origin'][0]-L)<.05 and abs(s['size']-12)<.01 and s['color']==0x00675f
                       for s in labels), tag+'section alignment or styling')
            rules = [g for g in page.get_drawings() if abs(g['rect'].width-w)<.15
                     and g['rect'].height<.1 and abs(g['rect'].x0-L)<.15]
            rules.sort(key=lambda d:d['rect'].y0)
            ensure(len(rules)==3, tag+'expected three frame rules')
            for g, (at, width) in zip(rules, [(15.4*mm,.65),(labels[3]['origin'][1]-18,.93),(H-40,.65)]):
                ensure(abs(g['rect'].y0-at)<.1 and abs(g['width']-width)<.01
                       and g['color']==(0.,0.,0.), tag+'rule position, weight or color')
            footer_text = ''.join(s['text'] for s in spans if s['origin'][1]>H-40)
            ensure(normal(footer_text)==normal(BRAND), tag+'unexpected footer or page number')
            ensure(not any('\ufffd' in s['text'] for s in spans if 'STIXGeneral' in s['font']),
                   tag+'missing glyph')
            if expected or preview:
                pix = page.get_pixmap(matrix=fitz.Matrix(2,2), colorspace=fitz.csRGB, alpha=False)
                if preview:
                    pix.save(preview / f'{i+1:03}.png')
                if expected:
                    ensure(hashlib.sha256(pix.samples).hexdigest()==expected[i], tag+'144 dpi mismatch')
    print(f'{count} pages passed layout checks' + (' and exact raster comparison' if expected else ''))


def digest(page):
    pix = page.get_pixmap(matrix=fitz.Matrix(2,2), colorspace=fitz.csRGB, alpha=False)
    return hashlib.sha256(pix.samples).hexdigest()
