"""Validate coverage and evidence links. The physics and semantic merges require a reviewer."""
import argparse
import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import urlparse


def require(test, message):
    if not test:
        raise ValueError(message)


def filled(obj, keys, label):
    for key in keys.split():
        require(isinstance(obj.get(key),str) and obj[key].strip(), f'{label}: missing {key}')


def index(rows, label):
    result = {}
    for row in rows:
        filled(row,'id',label)
        key = row['id']
        require(key not in result, f'Duplicate {label}: {key}')
        result[key] = row
    return result


def normalized(text):
    text = unicodedata.normalize('NFKC',text).casefold()
    return re.sub(r'[\s_–—.,:|/-]+','',text)


def audit(inventory, review, plan):
    selected = inventory['selected']
    require(selected and isinstance(selected,list) and all(isinstance(k,str) and k.strip() for k in selected),
            'Freeze the selected question IDs first')
    require(len(selected)==len(set(selected)), 'Duplicate inventory ID')
    questions = index(review['questions'], 'question')
    sources = index(review['sources'], 'reference')
    clusters = index(review['clusters'], 'conclusion')
    pages = index(plan['pages'], 'page')
    require(set(selected)==set(questions), 'Inventory mismatch: '+str(sorted(set(selected)^set(questions))))
    require(clusters and set(clusters)==set(pages), 'Plan and reviewed conclusion IDs differ')
    require(not review.get('pending'), 'Resolve pending questions and references before release')
    for key, source in sources.items():
        filled(source, 'kind title locator evidence', key)
        require(source['kind'] in ('book','official','textbook','training','paper'), 'Unknown source kind')
        url = urlparse(source.get('url',''))
        require((url.scheme in ('http','https') and url.hostname) or source.get('file'),
                'Cite a retrievable source for '+key)
    def refs(entry, key):
        values = entry.get('refs')
        require(isinstance(values,list) and values and set(values)<=set(sources), 'Unresolved evidence for '+key)
        return [sources[v] for v in values]
    members = {k:set() for k in clusters}
    used = set()
    skipped = []
    for key, q in questions.items():
        filled(q, 'source model conditions solution check', key)
        linked = q.get('links', [])
        require(isinstance(linked,list) and bool(linked) != bool(q.get('skip')),
                key+': provide findings or a reason for no reusable result')
        if not linked:
            filled(q,'skip',key)
            skipped.append(key)
        if q.get('refs'):
            refs(q,key)
        for item in linked:
            filled(item, 'cluster insight', key)
            cid = item['cluster']
            require(cid in members and key not in members[cid], 'Unknown or repeated link '+key+' -> '+cid)
            members[cid].add(key)
    signatures, headings = {}, {}
    for key, cl in clusters.items():
        page = pages[key]
        filled(page,'title topic source',key)
        filled(cl,'signature reason representative',key)
        for seen, value in ((signatures,cl['signature']),(headings,page['title'])):
            norm = normalized(value)
            require(norm and norm not in seen, f'Check duplicate {key} / {seen.get(norm)}: {value}')
            seen[norm] = key
        evidence = refs(cl,key)
        used.update(cl['refs'])
        rep = cl['representative']
        if cl.get('extension'):
            require(not members[key], key+': a selected finding is not an extension')
            filled(cl,'transfer example_check',key)
            require(len({src['id'] for src in evidence}) >= 2, key+': cross-check proposed extension')
            require(page['source']==rep, key+': external example mismatch')
        else:
            require(rep in members[key], key+': representative is not a supporting question')
            require(page['source']==questions[rep]['source'], key+': representative source mismatch')
        if cl.get('name_ref'):
            require(cl['name_ref'] in cl['refs'], key+': unverifiable name reference')
    if not any(sources[k]['kind']=='book' and sources[k].get('url') for k in used):
        filled(review, 'book_access_note', 'No linked online competition book')
        print('Book evidence exception:',review['book_access_note'])
    for merge in review.get('decisions', []):
        filled(merge,'candidate decision reason','merge log')
        require(merge['decision'] in ('merge','split','exclude','keep'), 'Invalid review decision')
        require(set(merge.get('targets',[]))<=set(clusters), 'Unknown decision target')
    print(f'{len(selected)} reviewed, {len(skipped)} with no reusable result, '
          f'{len(clusters)} distinct signatures, {sum(not v for v in members.values())} extensions')
    for key, ids in members.items():
        print(key, len(ids), ', '.join(sorted(ids)))
    return members


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for field in ('inventory','review','plan'):
        cli.add_argument(field,type=Path)
    a = cli.parse_args()
    audit(*(json.loads(p.read_text(encoding='utf-8')) for p in (a.inventory,a.review,a.plan)))
