"""Place original PDF questions. Keep the originals immutable and retain live text."""
import re
from pathlib import Path

import fitz
from typeset import W, H, L, R, w

BRAND = "Mike's Physics - Pocket Cosmos"


def ensure(condition, message):
    if not condition:
        raise ValueError(message)


def normal(text):
    return re.sub(r'\s+', '', text)


def one_page(src, number=1):
    doc = fitz.open()
    ensure(1 <= number <= len(src), f'Invalid page {number}')
    doc.insert_pdf(src, from_page=number-1, to_page=number-1, links=False, annots=False)
    return doc


def open_part(base, spec):
    with fitz.open(Path(base) / spec['file']) as src:
        if src.is_pdf:
            doc = one_page(src, spec.get('page', 1))
        else:
            with fitz.open(stream=src.convert_to_pdf(), filetype='pdf') as pdf:
                doc = one_page(pdf, spec.get('page', 1))
    page = doc[0]
    ensure(not page.rotation, 'Normalize rotation on a working copy before measuring the clip')
    box = fitz.Rect(spec.get('clip', page.rect))
    ensure(not box.is_empty and box in page.rect, f'Bad clip {box}')
    return doc, box


def erase(page, boxes, graphics=1, images=1):
    for box in boxes:
        box = fitz.Rect(box) & page.rect
        if not box.is_empty:
            page.add_redact_annot(box, fill=None, cross_out=False)
    page.apply_redactions(images=images, graphics=graphics, text=0)


def split(doc, cut):
    upper, lower = one_page(doc), one_page(doc)
    page = doc[0]
    erase(upper[0], [(0, cut, page.rect.width, page.rect.height)])
    erase(lower[0], [(0, 0, page.rect.width, cut)])
    ensure(normal(upper[0].get_text() + lower[0].get_text()) == normal(page.get_text()),
           'Split would change text or reading order')
    return upper, lower


def parts(base, q):
    doc, r = open_part(base, q)
    p = doc[0]
    if q.get('trimmed'):
        ensure(not any(k in q for k in ('remove','options_top','side')),
               'A trimmed question must already be clean, aligned and unnumbered')
        return [(doc, r)]
    erase(p, [(0, 0, p.rect.width, r.y0-1), (0, r.y1+1, p.rect.width, p.rect.height)])
    tokens = p.get_text('words')
    ensure(tokens, 'For scans supply an unnumbered, tightly trimmed question')
    label = q.get('remove')
    if label:
        initial = p.get_text().lstrip()
        ensure(tokens[0][4] == label and initial.startswith(label), 'Question label mismatch')
        ensure(re.fullmatch(r'(?:\(?\d+[.)]?|\(?[A-Za-z]\))', label), 'Unexpected label format')
        box = fitz.Rect(tokens[0][:4])
        erase(p, [box+(-.5,-.25,.6,.25)], graphics=0, images=0)
        ensure(normal(p.get_text()) == normal(initial[len(label):]), 'Lost text removing the number')
    tokens = p.get_text('words')
    ensure(tokens and not re.fullmatch(r'\d+[.)]',tokens[0][4]), 'Leading number remains')
    r.x0 = tokens[0][0]
    if 'options_top' not in q:
        ensure('side' not in q, 'Side layout needs an options split')
        return [(doc, r)]
    labels = q.get('labels', ['(A)', '(B)', '(C)', '(D)', '(E)'])
    opts = [t for t in tokens if t[4] in labels]
    ensure([t[4] for t in opts] == labels, 'Check all original choices and their order')
    stem, choices = split(doc, opts[0][1]-5)
    return [(stem, fitz.Rect(r.x0, r.y0, r.x1, q['options_top'])),
            (choices, fitz.Rect(min(t[0] for t in opts), opts[0][1]-2.3, r.x1, r.y1))]


def place_question(base, q, at, placements):
    blocks = parts(base, q)
    first, bb = blocks[0]
    def put(target, doc, clip):
        ensure(not clip.is_empty and clip in doc[0].rect, 'Invalid source clipping box')
        ensure(target.x0 >= L-.1 and target.x1 <= R+.1, 'Question outside margins')
        if not q.get('trimmed'):
            for x0,y0,x1,y1,word,*_ in doc[0].get_text('words'):
                ensure(fitz.Point((x0+x1)/2,(y0+y1)/2) in clip, 'Clipped text: '+word)
        placements.append((target, doc, clip))
    side = q.get('side')
    if side:
        stem, drawing = split(first, side['split'])
        clip = fitz.Rect(bb.x0, bb.y0, bb.x1, side['stem_end'])
        scale = w / clip.width
        box = fitz.Rect(L, at, R, at+clip.height*scale)
        put(box, stem, clip)
        at = box.y1+10
        ac = fitz.Rect(side['diagram'])
        az = side.get('scale', 1)
        center = L+side.get('center', 307)
        opt, oc = blocks[1]
        oc.x1 = side['choice_right']
        height = max(ac.height*az, oc.height*scale)
        ay = at+(height-ac.height*az)/2
        oy = at+(height-oc.height*scale)/2
        abox = fitz.Rect(center-ac.width*az/2, ay, center+ac.width*az/2, ay+ac.height*az)
        obox = fitz.Rect(L, oy, L+oc.width*scale, oy+oc.height*scale)
        ensure(obox.x1+6 <= abox.x0, 'Choices overlap illustration')
        put(abox, drawing, ac)
        put(obox, opt, oc)
        return at+height
    scale = min(w/bb.width, 1.055)
    for k, (src, clip) in enumerate(blocks):
        if k:
            at += 8
        box = fitz.Rect(L, at, L+clip.width*scale, at+clip.height*scale)
        put(box, src, clip)
        at = box.y1
    return at


def footer(path):
    if not path:
        return None
    with fitz.open(path) as src:
        doc = one_page(src)
    page = doc[0]
    ensure(abs(page.rect.width-W)<.1 and abs(page.rect.height-H)<.1, 'Expected an A4 framework')
    # A previous B handout already contains a dedicated brand form. Reuse only that
    # form, without nesting the lesson, questions or their transparency resources.
    forms = page.get_xobjects()
    strips = {x for x, _, parent, box in forms if parent == 0
              and all(abs(a-b)<.1 for a,b in zip(box,(0,0,W,37)))}
    originals = [x for x, name, parent, box in forms if parent in strips and name=='fullpage'
                 and all(abs(a-b)<.1 for a,b in zip(box,(0,0,W,H)))]
    if len(originals) == 1:
        form = originals[0]
        resources = doc.xref_get_key(form, 'Resources')[1]
        doc.xref_set_key(page.xref, 'Resources', resources)
        stream = doc.get_new_xref()
        doc.update_object(stream, '<<>>')
        doc.update_stream(stream, doc.xref_stream(form))
        page.set_contents(stream)
        page = doc.reload_page(page)
    else:
        erase(page, [(0, 0, W, H-37), (R-90, H-37, W, H)], graphics=2, images=2)
    ensure(normal(page.get_text()) == normal(BRAND), 'Check framework footer and page numbers')
    return doc
