"""Render a reviewed English competition handout using the approved B layout."""
import argparse
import io
import json
import re
import sys
from pathlib import Path

import fitz
from reportlab.pdfgen.canvas import Canvas

import art
import typeset as style
from excerpts import BRAND, ensure, footer, open_part, place_question
from typeset import (W, H, w, L, M, R, T, Tb, accent, ink, mut, tint, mm, eq, formula,
                     line, normalize_tex_tokens, rect, tidy, tx, wid, words)

BLACK = '#000000'
WEIGHT = .65
HEAD = 12.0
SITE = Path('website-production')
CATALOG = SITE / 'src/data/pocket_cosmos_physics_taxonomy_v1.json'
FRAMEWORK = SITE / 'pdf_export/framework.pdf'


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def locate(path):
    for base in (Path.cwd(), *Path.cwd().parents, *Path(__file__).resolve().parents):
        if (base/path).is_file():
            return base/path
    return None


def topics(tree):
    found = {}
    # The site's display codes are distinct from the canonical IDs used to tag questions.
    display = tree.get('display_codes', {'16':'14', '14':'15', '15':'16'})
    for n, root in enumerate(tree['taxonomy']):
        prefix = root['id']
        code = display.get(prefix, prefix)
        order = root.get('order', n) if prefix not in display else int(code)+1
        for j, child in enumerate(root.get('children', [])):
            key = child['id']
            ensure(key not in found and key.startswith(prefix+'.'), 'Invalid knowledge tree ID '+key)
            found[key] = ((order, child.get('order', j)), code+key[len(prefix):],
                          child['name_en'], root['name_en'])
    return found


def subhead(text, baseline):
    tx(L, baseline, text, HEAD, Tb, accent)


def header(topic):
    _, code, name, chapter = topic
    tx(L, 30.605, code, 12.55, Tb, accent)
    lab = L+wid(code, Tb, 12.55)+8
    total = wid(chapter, T, 10.4)+wid(name, Tb, 13.0)
    ratio = min(1, (R-lab-16.05)/total)
    ensure(ratio >= .92, 'Review unusually long taxonomy names for '+code)
    for anchor, text, size, font, color, align in (
            (lab,name,13.0,Tb,accent,0), (R,chapter,10.4,T,ink,1)):
        style.c.saveState()
        if ratio < 1:
            style.c.translate(anchor*(1-ratio), 0)
            style.c.scale(ratio, 1)
        tx(anchor, 30.605, text, size, font, color, align)
        style.c.restoreState()
    line(L, 15.4*mm, R, 15.4*mm, BLACK, WEIGHT)


def answer(d, at):
    subhead('Answer', at)
    if d.get('choice'):
        tx(L+wid('Answer',Tb,HEAD)+7, at, '('+d['choice']+')', 11.55, Tb, ink)
    y = at+6
    for i, item in enumerate(d['answer']):
        if isinstance(item, dict):
            body = item['math']
            size = 13.85
            hh = eq(normalize_tex_tokens(tidy(body)), size).height
            formula(body, M, y+hh/2+1, w-20, size, hh+2, ink)
            y += hh+3
        else:
            y = words(item, L, y, w, 65, 11.3, 'cs', ink, lead=1.30, vertical=False)
        if i+1 < len(d['answer']):
            y += 3.5
    return y


def compose(d, topic, base, use_fallback):
    placements = []
    header(topic)
    tx(L, 78, d['title'], 20.5, Tb, ink, 0, w-1)
    subhead('Conclusion', 100)
    ensure(not (d.get('equation') and d.get('note')), 'Choose a verbal or mathematical conclusion')
    h = 65 if d.get('equation') else 53 if d.get('note') else 30
    rect(L, 107, w, h, tint)
    rect(L, 107, 2.5, h, accent)
    words(d['conclusion'], L+11, 111, w-22, 21, 12.55, 'cb', ink, True, 1.2)
    if d.get('note'):
        words(d['note'], L+11, 132, w-22, 21, 12.05, 'cs', accent, True, 1.2)
    elif d.get('equation'):
        formula(d['equation'], M, 150, w-24, 16.8, 33, accent)
    y = 107+h+18
    subhead('Application Conditions', y)
    y = words(d['conditions'], L, y+5, w, 50, 11.35, lead=1.29, vertical=False)
    subhead('Derivation', y+17)
    dx, start = L+210, y+23
    if isinstance(d['diagram'], str):
        art.draw(style.c, d['diagram'], L, start)
    else:
        doc, clip = open_part(base, d['diagram'])
        placements.append((fitz.Rect(L,start,L+192,start+130), doc, clip))
    first, last = d['proof']
    t1 = words(first, dx, start+2, R-dx, 78, 11.4, 'cs', ink, lead=1.32, vertical=False)
    if d.get('proof_math'):
        formula(d['proof_math'], (dx+R)/2, t1+17.5, R-dx-1, 13.4, 29, accent)
        t1 += 35
    else:
        t1 += 9
    end = words(last, dx, t1, R-dx, 70, 11.4, 'cs', ink, lead=1.32, vertical=False)
    sep = max(end+10, start+139)
    line(L, sep, R, sep, BLACK, .93)
    ex = sep+18
    subhead('Example', ex)
    ref = d['source']
    ensure(not re.search(r'\s{2,}| / |^F\s+=|\s+$',ref), 'Use a compact reference')
    ensure(wid(ref,Tb,10.8)<w-90, 'Shorten the source citation')
    tx(R, ex, ref, 10.8, Tb, mut, 1)
    linkbox = fitz.Rect(R-wid(ref,Tb,10.8)-3, ex-11, R, ex+4)
    qend = place_question(base, d['question'], ex+9, placements)
    ans_end = answer(d, qend+19)
    ensure(ans_end < H-58, f'Answer overflow by {ans_end-H+58:.1f} pt. Edit or change the example.')
    if 'quick_reference' in d:
        spec = d['quick_reference']
        heading = 'Quick Reference'
        title = spec['title'].strip()
        ensure(title and wid(title,Tb,11.4)+wid(heading,Tb,HEAD)+16 <= w,
               'Shorten the Quick Reference title')
        table, clip = open_part(base, spec)
        baseline = ans_end+23
        top = baseline+8
        bottom = top+w*clip.height/clip.width
        ensure(bottom < H-58, 'Quick Reference overflow. Shorten or relocate the table.')
        subhead(heading, baseline)
        tx(R, baseline, title, 11.4, Tb, mut, 1)
        placements.append((fitz.Rect(L, top, R, bottom), table, clip))
    line(L, H-40, R, H-40, BLACK, WEIGHT)
    if use_fallback:
        style.c.setFillColor(style.color('#25303a'))
        style.c.setFont('Helvetica', 8.2)
        style.c.drawCentredString(M, 24, BRAND)
    print(f"{d['id']}  example {ex:.1f}  answer end {ans_end:.1f}  footer gap {H-40-ans_end:.1f} pt")
    return placements, linkbox


def render(plan, base, tree, framework):
    pages = plan['pages']
    idx = topics(tree)
    ensure(pages and len({p['id'] for p in pages}) == len(pages), 'Empty or duplicate pages')
    for d in pages:
        ensure(d['topic'] in idx, 'Unknown second-level topic '+d['topic'])
        for key in ['id','title','conclusion','conditions','diagram','proof','source','question','answer']:
            ensure(d.get(key), 'Missing '+key+' on '+d['id'])
    pages = sorted(pages, key=lambda d: idx[d['topic']][0])
    brand = footer(framework)
    if brand is None:
        print('PREVIEW ONLY: Helvetica substitute footer. Supply --framework for release.', file=sys.stderr)
    buf = io.BytesIO()
    style.c = Canvas(buf, pagesize=(W,H), pageCompression=1)
    insertions = []
    for d in pages:
        try:
            insertions.append(compose(d, idx[d['topic']], base, brand is None))
        except Exception as exc:
            raise ValueError(d['id']+': '+str(exc)) from exc
        style.c.showPage()
    style.c.save()
    out = fitz.open()
    with fitz.open(stream=buf.getvalue(), filetype='pdf') as body:
        out.insert_pdf(body)
    toc = []
    for i, p in enumerate(out):
        d = pages[i]
        placements, ref = insertions[i]
        for box, doc, clip in placements:
            p.show_pdf_page(box, doc, 0, clip=clip)
        if brand is not None:
            strip = fitz.Rect(0,H-37,W,H)
            p.show_pdf_page(strip, brand, 0, clip=strip)
        url = d['question'].get('url')
        if url:
            ensure(url.startswith('https://'), 'Use a verified HTTPS link')
            p.insert_link({'kind':fitz.LINK_URI, 'from':ref, 'uri':url})
        _, code, name, chapter = idx[d['topic']]
        if not i or pages[i-1]['topic'] != d['topic']:
            toc.append([1, code+' '+name, i+1])
        toc.append([2, d['title'], i+1])
    out.set_toc(toc)
    out.set_metadata({'title':plan.get('title', idx[pages[0]['topic']][3]),
                      'author':'Mike Wang | Pocket Cosmos'})
    out.subset_fonts()
    result = out.tobytes(garbage=4, deflate=True)
    out.close()
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('plan', type=Path)
    cli.add_argument('output', type=Path)
    for key in ('taxonomy','framework','inventory','review','preview-dir','compare'):
        cli.add_argument('--'+key, type=Path)
    cli.add_argument('--layout-only', action='store_true', help='Already reviewed reprints or tests only')
    cli.add_argument('--draft-footer', action='store_true', help='Permit a substitute footer for a preview')
    args = cli.parse_args()
    plan = read(args.plan)
    if not args.layout_only:
        from audit import audit
        ensure(args.inventory and args.review, 'Supply --inventory and --review for a new selection')
        audit(read(args.inventory), read(args.review), plan)
    tree = read(args.taxonomy) if args.taxonomy else plan.get('taxonomy')
    if not tree:
        path = locate(CATALOG)
        ensure(path, 'Provide --taxonomy with the current knowledge tree')
        tree = read(path)
    fw = args.framework or locate(FRAMEWORK)
    ensure(fw or args.draft_footer, 'Provide --framework with the original Pocket Cosmos A4 footer')
    ensure(not args.output.exists(), 'Use a new output filename')
    data = render(plan, args.plan.parent, tree, fw)
    from verify import check
    check(data, len(plan['pages']), args.preview_dir, args.compare)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('xb') as f:
        f.write(data)


if __name__ == '__main__':
    main()
