"""Offline integration test. Synthetic questions only, no live database access."""
from copy import deepcopy
import fitz
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor

from audit import audit
from render import read, render, topics
from verify import check


def inputs(base):
    c = Canvas(str(base/'practice.pdf'),pagesize=(600,800))
    c.setFont('Times-Roman',12)
    c.drawString(29,732,'1.')
    c.drawString(50,732,'A cart accelerates uniformly from 2 m/s to 8 m/s in 4 s.')
    c.drawString(50,716,'What is its displacement during this interval?')
    for i,v in enumerate([8,12,20,24,32]):
        c.drawString(80,695-12*i,f'({chr(65+i)}) {v} m')
    c.drawString(29,585,'2. A ball thrown vertically returns to its starting point under uniform gravity.')
    c.drawString(50,569,'What is its average velocity over the whole flight? Neglect air resistance.')
    c.showPage()
    c.save()
    c = Canvas(str(base/'graph.pdf'),pagesize=(192,130))
    c.setFillColor(HexColor('#e9f5f2'))
    p = c.beginPath()
    p.moveTo(30,19)
    for x,y in [(30,41),(166,107),(166,19)]:
        p.lineTo(x,y)
    p.close()
    c.drawPath(p, fill=1, stroke=0)
    c.setStrokeColor(HexColor('#11262a'))
    c.line(30,19,181,19)
    c.line(30,19,30,121)
    c.setDash(3,2)
    c.line(30,74,166,74)
    c.line(166,19,166,107)
    c.setDash()
    c.setLineWidth(1.6)
    c.setStrokeColor(HexColor('#00675f'))
    c.line(30,41,166,107)
    c.setFont('Times-Italic',12)
    for x,y,s in [(17,117,'v'),(5,71,'avg'),(177,5,'t'),(6,38,'start'),(155,114,'end')]:
        c.drawString(x,y,s)
    c.showPage()
    c.save()


def reject(fn, needle):
    try:
        fn()
    except ValueError as exc:
        if needle in str(exc):
            print('Rejected:', needle)
            return
        raise
    raise AssertionError('Accepted invalid case: '+needle)


def run(base):
    inputs(base)
    fixture = read(Path(__file__).resolve().parents[1]/'assets/example.json')
    inv, review, plan = [fixture[k] for k in ('inventory','review','plan')]
    audit(inv, review, plan)
    def make(p):
        return render(p,base,p['taxonomy'],None)
    check(make(plan),1)
    reject(lambda:audit({'selected':['practice-1','practice-2','missing']},review,plan),'Inventory mismatch')
    other, duplicate = deepcopy(plan), deepcopy(review)
    other['pages'].append(dict(other['pages'][0], id='copy', title='Different wording'))
    duplicate['clusters'].append(dict(duplicate['clusters'][0], id='copy'))
    reject(lambda:audit(inv,duplicate,other),'Check duplicate')
    bad = deepcopy(plan)
    bad['pages'][0]['question']['remove'] = '8.'
    reject(lambda:make(bad),'label mismatch')
    bad = deepcopy(plan)
    bad['pages'][0]['answer'] *= 16
    reject(lambda:make(bad),'Answer overflow')
    bad = deepcopy(plan)
    bad['pages'][0]['proof'][1] = ' '
    reject(lambda:audit(inv,review,bad),'nonempty derivation')
    probe = deepcopy(plan)
    pg = probe['pages'][0]
    pg['answer'].append(r'$I_G$, $\mathbf{L}_C$, $v_{cm}$, $T_C$, $G$ and $I_{\mathrm{CM}}$.')
    output = StringIO()
    with redirect_stdout(output):
        audit(inv,review,probe)
    report = output.getvalue()
    assert all(t in report for t in ('I_G',r'\mathbf{L}_C','v_{cm}'))
    assert 'T_C' not in report and r'I_{\mathrm{CM}}' not in report
    # Use a small table as a separate object. Check reading order in the rendered page.
    table = Canvas(str(base/'table.pdf'), pagesize=(490,40))
    table.drawString(10,17,'Uniform acceleration')
    table.showPage()
    table.save()
    extra = deepcopy(plan)
    pg = extra['pages'][0]
    pg['quick_reference'] = {'file':'table.pdf','title':'Kinematics'}
    audit(inv,review,extra)
    data = make(extra)
    check(data,1)
    with fitz.open(stream=data,filetype='pdf') as doc:
        p = doc[0]
        assert p.search_for('Answer')[0].y1 < p.search_for('Quick Reference')[0].y0
        assert p.search_for('Quick Reference')[0].y1 < p.search_for('Uniform acceleration')[0].y0
    pg['quick_reference']['file'] = 'graph.pdf'
    reject(lambda:audit(inv,review,extra),'reference table')
    reject(lambda:make(extra),'Quick Reference overflow')
    tree = {'taxonomy':[{'id':'16','name_en':'AC','children':[{'id':'16.01','name_en':'AC'}]}]}
    if topics(tree)['16.01'][1] != '14.01':
        raise AssertionError('Canonical vs display topic')
    print('Self-test passed')


if __name__ == '__main__':
    with TemporaryDirectory() as tmp:
        run(Path(tmp))
