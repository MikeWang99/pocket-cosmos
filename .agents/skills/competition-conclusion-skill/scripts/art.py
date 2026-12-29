"""Vector diagrams from the approved lesson, with a top-left page origin."""
import math
from reportlab.lib.colors import HexColor as color
from typeset import W, H, L, R, M, T, Ti, ink, mut, accent, tint, grid, warm, white
import typeset as style

def draw(canvas, key, x, y):
    """Draw a 192 x 130 pt illustration in the left derivation column."""
    global c
    c = canvas
    if key == 'angular-area':
        area_graph(x + 96, y + 65)
    elif key in ('rod-cm', 'tipping-cm'):
        sketch(x + 96, y + 65, key[:-3], 0.965, cm=True)
    elif key in ('cutout', 'tipping', 'rod', 'pulley'):
        sketch(x + 96, y + 65, key, 0.965)
    else:
        raise ValueError('Unknown built-in diagram: ' + key)

def emaths(x,y,t,z=11.5,co=None,b=100):
    style.formula(t,x,y,b,z,25,co or ink)

tx, line, rect = style.tx, style.line, style.rect

def arr(x, y, X, Y, col=accent, lw=1.4, tip=6):
    line(x, y, X, Y, col, lw)
    ang = math.atan2(Y - y, X - x)
    for delta in [-0.43, 0.43]:
        line(X, Y, X - tip * math.cos(ang + delta), Y - tip * math.sin(ang + delta), col, lw)

def circ(x, y, r, f=None, edge=ink, lw=1.1):
    c.setStrokeColor(color(edge))
    c.setLineWidth(lw)
    if f:
        c.setFillColor(color(f))
    c.circle(x, H - y, r, fill=int(bool(f)), stroke=1)

def dot(x, y, col=ink, rad=2.3):
    circ(x, y, rad, col, col)

def path(coords, f=tint, edge=accent):
    c.saveState()
    c.setFillColor(color(f))
    c.setStrokeColor(color(edge))
    c.setLineWidth(0.7)
    p = c.beginPath()
    p.moveTo(coords[0][0], H - coords[0][1])
    for (x, y) in coords[1:]:
        p.lineTo(x, H - y)
    p.close()
    c.drawPath(p, fill=1, stroke=1)
    c.restoreState()

def sketch(cx, cy, key, scale=1, cm=False):
    c.saveState()
    c.translate(cx - scale * M, (1 - scale) * H - cy + scale * 365)
    c.scale(scale, scale)
    x = M
    y = 365

    def seg(a, b, col=ink, lw=1.0):
        line(x + a[0], y + a[1], x + b[0], y + b[1], col, lw)

    def dash(a, b, col=mut, lw=0.72, pattern=(3, 2.2)):
        c.saveState()
        c.setDash(*pattern)
        seg(a, b, col, lw)
        c.restoreState()

    def arrow(a, b, co=accent, lw=1.35, tip=5):
        arr(x + a[0], y + a[1], x + b[0], y + b[1], co, lw, tip)

    def lbl(pt, t, z=11.5, co=ink):
        emaths(x + pt[0], y + pt[1], t, z, co)

    def point(pt, co=ink, r=1.65):
        dot(x + pt[0], y + pt[1], co, r)

    def circle(pt, r, fill, border=ink, lw=1):
        circ(x + pt[0], y + pt[1], r, fill, border, lw)

    def polygon(points, col, stroke=ink):
        path([(a + x, b + y) for (a, b) in points], col, stroke)

    def arc(pt, r, a, b, co=mut, lw=0.8, dashed=False):
        c.saveState()
        c.setStrokeColor(color(co))
        c.setLineWidth(lw)
        if dashed:
            c.setDash(3, 2)
        X = x + pt[0]
        Y = H - (y + pt[1])
        c.arc(X - r, Y - r, X + r, Y + r, a, b - a)
        c.restoreState()
    if key == 'cutout':
        O = (0, -3)
        C = (31.5, -3)
        r = 63
        circle(O, r, tint, ink, 1.2)
        circle(C, r / 2, white, accent, 1.05)
        for k in range(-4, 5):
            u = k * 6
            half = math.sqrt(31.5 ** 2 - u * u)
            seg((31.5 + (u - half) * 0.7071, -3 + (u + half) * 0.7071), (31.5 + (u + half) * 0.7071, -3 + (u - half) * 0.7071), grid, 0.46)
        arc(C, r / 2, 0, 360, accent, 1.05, True)
        dash((-72, -3), (71, -3), mut, 0.65)
        seg((0, -3), C, accent, 1.55)
        arrow((0, -3), (-44.55, -47.55), ink, 1, 4.4)
        lbl((-29, -20), 'R', 12)
        for p in [O, C]:
            point(p, ink, 2.25)
            circle(p, 4.1, None, ink, 0.7)
        lbl((-8, 7), 'O', 12)
        lbl((38, 7), 'C', 12)
        dash((0, 1), (0, 44))
        dash((31.5, 2), (31.5, 44))
        arrow((0, 39), (31.5, 39), accent, 0.9, 4)
        arrow((31.5, 39), (0, 39), accent, 0.9, 4)
        lbl((15.75, 49), 'd', 11.8, accent)
        arrow((31.5, -3), (31.5, -34.5), warm, 1.15, 4)
        rect(x + 35, y - 22, 20, 11, white)
        lbl((45, -16.2), 'R/2', 11.2, warm)
    elif key == 'tipping':
        ang = math.radians(23)
        cs = math.cos(ang)
        sn = math.sin(ang)

        def loc(u, v):
            return (u * cs + v * sn, -1 + u * sn - v * cs)
        a = 64
        h = a / 3
        G = loc(0, h)
        D = loc(0, 0)
        B = loc(a, 0)
        F = loc(h * math.tan(ang), 0)
        polygon([loc(-a, 0), loc(0, a), B], tint, ink)
        for j in range(-86, 90, 8):
            seg(loc(j, 0), loc(j - 2, -5), grid, 0.6)
        seg(loc(-91, 0), loc(101, 0), ink, 1.3)
        dash(loc(0, a), D, mut)
        seg(G, D, accent, 1.2)
        seg(loc(0, 5), loc(5, 5), accent, 0.65)
        seg(loc(5, 5), loc(5, 0), accent, 0.65)
        for u in [0, 64]:
            dash(loc(u, -3), loc(u, -21), mut, 0.64)
        arrow(loc(0, -16), loc(64, -16), accent, 1, 4)
        arrow(loc(64, -16), loc(0, -16), accent, 1, 4)
        lbl(loc(32, -24), 'b', 12.2, accent)
        dash(G, (G[0], 54), warm, 0.86)
        arrow(G, (G[0], 31), warm, 1.4, 5)
        point(G)
        point(B)
        point(F, warm)
        if cm:
            lbl((G[0] + 13, G[1] - 7), r'\mathrm{CM}', 10.6)
        else:
            lbl((G[0] + 9, G[1] - 7), 'G', 12)
        lbl((G[0] - 14, 32), 'mg', 11.7, warm)
        lbl(loc(-8, 11), 'H', 11.5, accent)
        lbl((B[0] + 4, B[1] - 10), 'B', 11.2)
        P = loc(101, 0)
        seg((P[0] - 34, P[1]), P, mut, 0.7)
        arc(P, 18, 157, 180, mut)
        lbl((P[0] - 25.9, P[1] - 5.6), '\\theta', 10.8)
    elif key == 'rod':
        theta = math.radians(28.5)
        r = 60
        cs = math.cos(theta)
        sn = math.sin(theta)
        a = math.cos(2 * theta)
        b = math.sin(2 * theta)
        O = (-15, 3)
        A = (O[0] - r * a, O[1] + r * b)
        B = (O[0] + r, O[1])
        P = (O[0] + r * a, O[1] - r * b)
        ell = 4 * r * a / cs
        G = (A[0] + 0.5 * ell * cs, A[1] - 0.5 * ell * sn)
        E = (A[0] + ell * cs, A[1] - ell * sn)

        def shift(q, t, v):
            return (q[0] + cs * t - sn * v, q[1] - sn * t - cs * v)
        arc(O, r, 0, 180, mut, 0.85, True)
        arc(O, r, 180, 360, ink, 1.5)
        dash((O[0] - r - 9, O[1]), (B[0] + 48, O[1]), mut, 0.75)
        dash(A, P, accent, 1.0)
        dash(B, P, accent, 1.0)
        dash(P, (P[0], G[1] + 9), warm, 0.94)
        seg(A, E, ink, 2.2)
        arrow(A, (A[0] + 38 * a, A[1] - 38 * b), accent, 1.55, 5.4)
        arrow(B, shift(B, 0, 35), accent, 1.55, 5.4)
        arrow(G, (G[0], G[1] + 44), warm, 1.55, 5.2)
        for pt in (O, A, B, G):
            point(pt)
        point(P, warm, 2.45)
        seg(shift(B, -7, 0), shift(B, -7, 7), accent, 0.74)
        seg(shift(B, -7, 7), shift(B, 0, 7), accent, 0.74)
        arc(O, 18, 0, 57, mut)
        arc(B, 23, 0, 28.5, mut)
        lbl((O[0] + 22, O[1] - 12.3), '2\\theta', 11)
        lbl((B[0] + 30, O[1] - 7.6), '\\theta', 11)
        lbl((P[0] + 1, P[1] - 10), 'P', 12, warm)
        lbl((O[0] - 10, O[1] - 6), 'O', 11.4)
        if cm:
            lbl((G[0] - 14, G[1] - 7.4), r'\mathrm{CM}', 10.6)
        else:
            lbl((G[0] - 8, G[1] - 7.4), 'G', 11.4)
        lbl((G[0] + 12, G[1] + 41), 'mg', 11.7, warm)
        lbl((A[0] - 9, A[1] + 5), 'A', 11.8)
        lbl((B[0] + 8, B[1] + 7), 'B', 11.8)
        lbl((A[0] + 4, A[1] - 27), 'N_A', 11.7, accent)
        lbl((B[0] + 5, B[1] - 25), 'N_B', 11.7, accent)
    elif key == 'pulley':
        O = (0, -29)
        r = 31
        circle(O, r, tint, ink, 1.2)
        circle(O, 4.6, white, ink, 0.9)
        point(O, ink)
        seg((4.6, -29), (30.5, -29), mut, 0.8)
        lbl((16, -37), 'R', 10.9)
        arc(O, 20, 104, 212, accent, 1.2)
        t = math.radians(104)
        pt = (20 * math.cos(t), -29 - 20 * math.sin(t))
        arrow((pt[0] - 4, pt[1] + 1.44), pt, accent, 1.15, 4)
        lbl((-31, -56), '\\alpha', 13.6, accent)
        for (s, h, tag) in [(-1, 15, 'm'), (1, 30, 'M')]:
            seg((s * r, -29), (s * r, h), mut, 0.73)
            arrow((s * r, -29), (s * r, -29 + (27 if s < 0 else 42)), accent, 1.6, 5)
            lbl((s * 48, -17 if s < 0 else -9), 'T_' + tag, 12.7, accent)
            a = 12 if s < 0 else 16
            polygon([(s * r - a, h), (s * r + a, h), (s * r + a, h + 2 * a), (s * r - a, h + 2 * a)], tint)
            lbl((s * r, h + a), tag, 13)
            arrow((s * 59, h + a + 13 if s < 0 else h + a - 13), (s * 59, h + a - 13 if s < 0 else h + a + 13), warm, 1.32, 5)
            lbl((s * 71, h + a), 'a', 13, warm)
    c.restoreState()

def area_graph(cx, cy):
    x0 = cx - 73
    x1 = cx - 32
    x2 = cx + 35
    x3 = cx + 76
    top = cy - 44
    bot = cy + 36

    def shade(pts, fill):
        shape = c.beginPath()
        for (k, (x, y)) in enumerate(pts):
            (shape.moveTo if k == 0 else shape.lineTo)(x, H - y)
        shape.close()
        c.setFillColor(color(fill))
        c.drawPath(shape, stroke=0, fill=1)
    shade([(x0, bot), (x1, top), (x1, bot)], '#a3d8cd')
    rect(x1, top, x2 - x1, bot - top, '#def1eb')
    shade([(x2, bot), (x2, top), (x3, bot)], '#a3d8cd')
    c.saveState()
    c.setDash(2.6, 2.1)
    for x in [x1, x2]:
        line(x, top, x, bot, mut, 0.72)
    line(x0, top, x1, top, mut, 0.75)
    c.restoreState()
    for (x, X, y, Y) in [(x0, x1, bot, top), (x1, x2, top, top), (x2, x3, top, bot)]:
        line(x, y, X, Y, accent, 1.8)
    arr(x0, bot, x0, top - 17, ink, 1, 4.4)
    arr(x0, bot, x3 + 13, bot, ink, 1, 4.4)
    for (x, y, lab, fs, col) in [(x0 - 10, top - 18, '\\omega', 13, ink), (x0 - 12, top, '\\omega_0', 12.8, accent), (x0 - 7, bot + 7, '0', 10, ink), (x3 + 14, bot + 10, 't', 12.5, ink), (cx + 1.5, cy - 4, '\\Delta\\theta', 16.5, accent)]:
        emaths(x, y, lab, fs, col, 40)
    for x in [x1, x2]:
        dot(x, top, accent, 1.9)
    for (x, X, name) in [(x0, x1, 'Speed up'), (x1, x2, 'Steady speed'), (x2, x3, 'Slow down')]:
        tx((x + X) / 2, bot + 13, name, 9.55, Ti, mut, 0.5, X - x - 1)
