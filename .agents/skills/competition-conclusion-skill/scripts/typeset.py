"""Pocket Cosmos B layout. All dimensions in points, origin at the top left."""
import functools
import re
from pathlib import Path
import matplotlib as mpl
from matplotlib.mathtext import MathTextParser
from matplotlib.font_manager import FontProperties
from reportlab.lib.colors import HexColor as color
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.ttfonts import TTFont

W, H = A4
L = 18 * mm
R, M, w = W - L, W / 2, W - 2 * L
ink, mut, accent = '#11262a', '#395052', '#00675f'
grid, tint, warm, white = '#bcd9d5', '#e9f5f2', '#b44d20', '#ffffff'
T, Tb, Ti = 'PocketSerif', 'PocketSerif-Bold', 'PocketSerif-Italic'
mpl.rcParams['mathtext.fontset'] = 'stix'
parser = MathTextParser('path')
mathfonts = {}
c = None

def reg(name, file):
    pm.registerFont(TTFont(name, str(file)))

for family, kind in [(T,''),(Tb,'Bol'),(Ti,'Italic')]:
    reg(family, Path(mpl.get_data_path()) / 'fonts/ttf' / ('STIXGeneral'+kind+'.ttf'))

def wid(s, f, sz):
    return pm.stringWidth(s, f, sz)

def tx(x, y, s, z=11, f=T, cl=ink, align=0, mw=None):
    s = str(s)
    missing = [ch for ch in s if ord(ch) not in pm.getFont(f).face.charToGlyph]
    if missing:
        raise ValueError(f'Unsupported STIX text {missing}. Use inline math or edit the text.')
    size = wid(s, f, z)
    if mw and size > mw:
        z *= mw / size
        if z < 8 or (mw > 300 and z < 16):
            raise ValueError('Shorten title or label: ' + s)
        size = mw
    x -= align * size
    if x < L - 2 or x + size > R + 2:
        raise ValueError('Outside text margins: ' + s)
    c.setFillColor(color(cl))
    c.setFont(f,z)
    c.drawString(x,H-y,s)

def rect(x, y, b, h, bg):
    c.setFillColor(color(bg))
    c.rect(x,H-y-h,b,h,stroke=0,fill=1)

def line(x, y, X, Y, cl, lw):
    c.setStrokeColor(color(cl))
    c.setLineWidth(lw)
    c.line(x,H-y,X,H-Y)

def tidy(s):
    return re.sub(r'\\(mathrm|sqrt|hat|vec|mathit|mathbf)\s+([A-Za-z0-9])',r'\\\1{\2}',s).replace(r'\tfrac',r'\frac')

def normalize_tex_tokens(s):
    return re.sub(r'\\(le|ge)(?![A-Za-z])',lambda m:m[0]+'q',s)

@functools.lru_cache(None)
def eq(src, size):
    src = re.sub('\\\\mathbf\\s+([A-Za-z])', '\\\\mathbf{\\1}', src)
    src = re.sub('\\\\frac([0-9])([0-9a-zA-Z])', '\\\\frac{\\1}{\\2}', src)
    src = src.replace('\\lvert', '\\vert').replace('\\rvert', '\\vert')
    a = parser.parse('$' + src + '$', 72, FontProperties(size=size))
    for (f, sz, num, x, y) in a.glyphs:
        if f.fname not in mathfonts:
            name = 'm' + str(len(mathfonts))
            reg(name, f.fname)
            mathfonts[f.fname] = name
        if num not in pm.getFont(mathfonts[f.fname]).face.charToGlyph:
            raise ValueError(f'Missing math glyph {num}')
    return a

def expr(src, x, y, size=16, mw=w - 16, mh=40, col=ink):
    a = eq(src, size)
    sc = min(1, mw / a.width, mh / a.height)
    if size * sc < 8:
        raise ValueError('Simplify formula: ' + src)
    c.saveState()
    c.setFillColor(color(col))
    c.translate(x - a.width * sc / 2, H - y - (a.height / 2 - a.depth) * sc)
    c.scale(sc, sc)
    for (f, sz, num, X, Y) in a.glyphs:
        c.setFont(mathfonts[f.fname], sz)
        c.drawString(X, Y, chr(num))
    for (X, Y, b, h) in a.rects:
        c.rect(X, Y, b, h, stroke=0, fill=1)
    c.restoreState()

def words(s, x, y, width, height, sz=11.3, ff='cs', col=None, center=False, lead=1.4, vertical=True):
    if col is None:
        col = ink

    def trans(s):
        return re.sub('\\s+', ' ', s.strip())
    s = trans(tidy(s))
    if s.count('$') % 2:
        raise ValueError('Unpaired math delimiter')
    z = sz
    while True:
        rows = []
        row = []
        d = 0
        for t in re.findall('\\$[^$]+\\$|[a-zA-ZÀ-ž0-9]+(?:\\.[0-9]+)?|.', s):
            if t[0] == '$':
                v = eq(normalize_tex_tokens(t[1:-1]), z + 1.0)
                b = v.width + 1.1
                f = None
            else:
                v = None
                f = Tb if ff == 'cb' else Ti if ff == 'ci' else T
                b = wid(t, f, z)
            if d + b > width - 4 and row and (t not in '，。、。；：？！）〕.,)】”’'):
                carry = []
                if row[-1][0] in '（【“「(':
                    carry = [row.pop()]
                rows.append(row)
                row = carry
                d = sum((a[1] for a in row))
            if not row and t == ' ':
                continue
            row.append((t, b, f, v))
            d += b
        if row:
            rows.append(row)
        hs = [max([z * lead] + [r[3].height + 2 for r in line0 if r[3]]) for line0 in rows]
        if sum(hs) <= height + 0.1 and max((sum((p[1] for p in rr)) for rr in rows)) <= width + 2:
            break
        z = round(z - 0.15, 2)
        if z < 10.55:
            raise ValueError('Shorten text to fit: ' + s[:65])
    if vertical:
        y += (height - sum(hs)) / 2
    for (rr, h) in zip(rows, hs):
        xx = x + (width - sum((p[1] for p in rr))) / 2 if center else x
        for (t, b, f, v) in rr:
            if v:
                expr(normalize_tex_tokens(t[1:-1]), xx + b / 2, y + h * 0.49, z + 1, b, h - 1, col)
            else:
                tx(xx, y + h * 0.5 + z * 0.316, t, z, f, col)
            xx += b
        y += h
    return y

def formula(t, x, y, b, z=16, h=34, co=None):
    expr(normalize_tex_tokens(tidy(t)), x, y, z, b, h, co or ink)
