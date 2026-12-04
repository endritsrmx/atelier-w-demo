#!/usr/bin/env python3
"""Konfigurator-Modell «Kissengehäuse mit Tourbillon» als SVG (Vorder- und Rückseite) + CSS.

kind='dc'     → Variante für die Design-Seite (Platzhalter {{ … }} der Laufzeit)
kind='static' → Variante für das statische Paket (IDs, die app.js befüllt)
"""
import math

CX, CY = 210, 300

FINISH = [
    dict(id='poliert', label='Poliert', sw='linear-gradient(135deg,#fdfefe,#8f9ba5 55%,#eef2f5)', overlay='none', bevel='rgba(255,255,255,0.85)', facet=0.55),
    dict(id='gebuerstet', label='Gebürstet', sw='linear-gradient(135deg,#e7ecef,#c5ced6 50%,#9aa6b0)', overlay='url(#aw-brush)', bevel='rgba(255,255,255,0.45)', facet=0.28),
    dict(id='pvd', label='Schwarz PVD', sw='linear-gradient(135deg,#4a4f56,#1c1e22)', overlay='none', bevel='rgba(255,255,255,0.12)', facet=0.12),
]
DIAL = [
    dict(id='blau', label='Metallblau', sw='radial-gradient(circle at 35% 30%,#8eb0d2,#3d6fa3 40%,#1e4d7c 70%,#10283f)', mini='#2e5a88', stops=['#8eb0d2', '#3d6fa3', '#1e4d7c', '#10283f']),
    dict(id='smaragd', label='Smaragd', sw='radial-gradient(circle at 35% 30%,#8ff0d6,#2fc29c 40%,#169a7b 70%,#0a5544)', mini='#1fa585', stops=['#8ff0d6', '#2fc29c', '#169a7b', '#0a5544']),
    dict(id='silber', label='Silber', sw='radial-gradient(circle at 35% 30%,#f6f8f9,#c5ced6 60%,#8f9aa4)', mini='#d0d7dd', stops=['#f6f8f9', '#d8dee3', '#b9c2ca', '#8f9aa4']),
    dict(id='graphit', label='Graphit', sw='radial-gradient(circle at 35% 30%,#727981,#3d4248 55%,#15181b)', mini='#3d4248', stops=['#727981', '#43484f', '#2a2e33', '#15181b']),
    dict(id='elfenbein', label='Elfenbein', sw='radial-gradient(circle at 35% 30%,#fdfbf5,#efe9da 55%,#bdb299)', mini='#efe9da', stops=['#fdfbf5', '#f0eadc', '#ddd4c0', '#bdb299']),
]
LIGHT_DIALS = ['silber', 'elfenbein']
HANDS = [
    dict(id='pfeil', label='Pfeil', icon='M5 40 H7 V15 H11 L6 0 L1 15 H5 Z',
         hl='M210 246 L207.6 246 L207.6 226 L200 226 L210 203 Z', hr='M210 246 L212.4 246 L212.4 226 L220 226 L210 203 Z',
         ml='M210 246 L207 246 L207 194 L210 184 Z', mr='M210 246 L213 246 L213 194 L210 184 Z'),
    dict(id='dauphine', label='Dauphine', icon='M6 40 L1.5 30 L6 0 L10.5 30 Z',
         hl='M210 248 L203.5 236 L210 203 Z', hr='M210 248 L216.5 236 L210 203 Z',
         ml='M210 248 L204.5 234 L210 184 Z', mr='M210 248 L215.5 234 L210 184 Z'),
    dict(id='baton', label='Baton', icon='M3.5 0 H8.5 V40 H3.5 Z',
         hl='M206 246 H210 V205 H206 Z', hr='M210 246 H214 V205 H210 Z',
         ml='M207 246 H210 V186 H207 Z', mr='M210 246 H213 V186 H210 Z'),
    dict(id='feuille', label='Feuille', icon='M6 40 C0 28 1 12 6 0 C11 12 12 28 6 40 Z',
         hl='M210 248 C201 234 202 216 210 203 Z', hr='M210 248 C219 234 218 216 210 203 Z',
         ml='M210 248 C202 230 204 204 210 184 Z', mr='M210 248 C218 230 216 204 210 184 Z'),
]
STRAP = [
    dict(id='stahl', label='Stahl', sw='linear-gradient(90deg,#9aa6b0,#e7ecef,#9aa6b0)', mini='#b8c2ca'),
    dict(id='leder-braun', label='Leder braun', sw='linear-gradient(90deg,#4f3523,#7a5539,#4f3523)', mini='#6b4a32'),
    dict(id='leder-schwarz', label='Leder schwarz', sw='linear-gradient(90deg,#141416,#2e2e32,#141416)', mini='#232325'),
    dict(id='kautschuk', label='Kautschuk blau', sw='linear-gradient(90deg,#18304c,#25456a,#18304c)', mini='#23405f'),
]
ROMAN = ['XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']

R_DIAL, R_CHAP_O, R_CHAP_I, R_NUM = 118, 116, 92, 104
R_RING_O, R_RING_I = 60, 48


def n(v):
    r = round(v, 2)
    return str(int(r)) if r == int(r) else f'{r:.2f}'.rstrip('0').rstrip('.')


def pol(r, deg):
    a = math.radians(deg)
    return CX + math.sin(a) * r, CY - math.cos(a) * r


def cushion(a, r=None, b=None, cx=CX, cy=CY, ex=3.3, steps=96):
    """Kissenform als Superellipse |x/a|^e + |y/a|^e = 1: gewölbte Seiten, weiche Ecken, ohne Knicke."""
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        c, s_ = math.cos(t), math.sin(t)
        x = cx + a * math.copysign(abs(c) ** (2 / ex), c)
        y = cy + a * math.copysign(abs(s_) ** (2 / ex), s_)
        pts.append(f'{"M" if i == 0 else "L"}{x:.1f} {y:.1f}')
    return ''.join(pts) + 'Z'


def lg(id_, stops, x1=0, y1=0, x2=1, y2=1):
    s = ''.join(f'<stop offset="{o}" stop-color="{c}"></stop>' for o, c in stops)
    return f'<linearGradient id="{id_}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{s}</linearGradient>'


def rg(id_, stops, cx=0.5, cy=0.5, r=0.5):
    s = ''
    for t in stops:
        op = f' stop-opacity="{t[2]}"' if len(t) == 3 else ''
        s += f'<stop offset="{t[0]}" stop-color="{t[1]}"{op}></stop>'
    return f'<radialGradient id="{id_}" cx="{cx}" cy="{cy}" r="{r}">{s}</radialGradient>'


def grain_pattern():
    seed = 7
    def rnd():
        nonlocal seed
        seed = (seed * 1103515245 + 12345) & 0x7fffffff
        return seed / 0x7fffffff
    dots = []
    for i in range(46):
        x, y, r = rnd() * 24, rnd() * 24, 0.3 + rnd() * 0.45
        light = rnd() > 0.45
        dots.append(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="{"#ffffff" if light else "#000000"}" opacity="{n(0.55 if light else 0.35)}"></circle>')
    return f'<pattern id="aw-grain" width="24" height="24" patternUnits="userSpaceOnUse">{"".join(dots)}</pattern>'


def defs():
    out = ['<defs>']
    out.append(lg('aw-case-poliert', [(0, '#fdfefe'), (0.3, '#aab5be'), (0.48, '#f7f9fa'), (0.7, '#7f8b96'), (1, '#e9eef1')]))
    out.append(lg('aw-case-gebuerstet', [(0, '#e7ecef'), (0.4, '#c5ced6'), (0.75, '#9aa6b0'), (1, '#dfe5ea')]))
    out.append(lg('aw-case-pvd', [(0, '#555a61'), (0.4, '#26292e'), (0.75, '#141619'), (1, '#3a3e44')]))
    out.append(lg('aw-bezel-poliert', [(0, '#7f8b96'), (0.28, '#f7f9fa'), (0.52, '#a3aeb8'), (0.78, '#fdfefe'), (1, '#8d99a3')], 1, 0, 0, 1))
    out.append(lg('aw-bezel-gebuerstet', [(0, '#a7b2bb'), (0.35, '#e7ecef'), (0.7, '#b9c3cc'), (1, '#d4dbe0')], 1, 0, 0, 1))
    out.append(lg('aw-bezel-pvd', [(0, '#1c1e22'), (0.35, '#4a4f56'), (0.7, '#202328'), (1, '#3a3e44')], 1, 0, 0, 1))
    out.append('<linearGradient id="aw-facet" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity="0.9"></stop><stop offset="0.45" stop-color="#ffffff" stop-opacity="0"></stop><stop offset="1" stop-color="#ffffff" stop-opacity="0.35"></stop></linearGradient>')
    out.append('<pattern id="aw-brush" width="6" height="2.4" patternUnits="userSpaceOnUse"><rect width="6" height="1" fill="#ffffff" opacity="0.18"></rect></pattern>')
    for dd in DIAL:
        st = dd['stops']
        out.append(rg(f'aw-dial-{dd["id"]}', [(0, st[0]), (0.35, st[1]), (0.7, st[2]), (1, st[3])], 0.38, 0.3, 0.85))
    out.append(grain_pattern())
    out.append(rg('aw-vignette', [(0.62, '#000000', 0), (1, '#000000', 0.28)]))
    out.append(rg('aw-rehaut', [(0.9, '#8d99a3'), (1, '#dfe5ea')]))
    out.append(lg('aw-steel-c', [(0, '#9aa6b0'), (0.3, '#e7ecef'), (0.7, '#c5ced6'), (1, '#8d99a3')], 0, 0, 1, 0))
    out.append(lg('aw-steel-s', [(0, '#8d99a3'), (0.5, '#d4dbe0'), (1, '#a7b2bb')], 0, 0, 1, 0))
    out.append(lg('aw-l-braun', [(0, '#4f3523'), (0.5, '#7a5539'), (1, '#4f3523')], 0, 0, 1, 0))
    out.append(lg('aw-l-schwarz', [(0, '#141416'), (0.5, '#2e2e32'), (1, '#141416')], 0, 0, 1, 0))
    out.append(lg('aw-rubber', [(0, '#18304c'), (0.5, '#25456a'), (1, '#18304c')], 0, 0, 1, 0))
    # Tourbillon
    out.append(rg('aw-tb-plate', [(0, '#4a5058'), (0.7, '#2a2e33'), (1, '#16191c')], 0.45, 0.4, 0.65))
    out.append(lg('aw-tb-ring', [(0, '#e7ecef'), (0.35, '#9aa6b0'), (0.6, '#f4f6f8'), (1, '#7d8a97')], 0, 0, 1, 1))
    out.append(lg('aw-gold', [(0, '#f3dc9e'), (0.45, '#c99a4a'), (0.75, '#e9c983'), (1, '#9c7432')], 0, 0, 1, 1))
    out.append(lg('aw-cage-steel', [(0, '#f8fafb'), (0.5, '#b9c3cc'), (1, '#e7ecef')], 0, 0, 1, 1))
    out.append(rg('aw-blue', [(0, '#7aa6ff'), (0.45, '#2f5bd3'), (1, '#142a72')], 0.35, 0.3, 0.75))
    out.append(rg('aw-ruby', [(0, '#ff6b8f'), (0.5, '#b0103a'), (1, '#5c0019')], 0.35, 0.3, 0.75))
    out.append(rg('aw-glass', [(0, '#ffffff', 0.22), (1, '#ffffff', 0)]))
    out.append(rg('aw-glow', [(0, '#ffffff', 0.2), (1, '#ffffff', 0)]))
    out.append(rg('aw-shadow', [(0, '#000000', 0.35), (1, '#000000', 0)]))
    out.append(f'<clipPath id="aw-dialclip"><circle cx="{CX}" cy="{CY}" r="{R_DIAL}"></circle></clipPath>')
    # Bogen für den Zifferblatt-Text (unten, von links nach rechts)
    ra = 83
    x0, y0 = pol(ra, 240); x1, y1 = pol(ra, 120)
    out.append(f'<path id="aw-dialarc" d="M{n(x0)} {n(y0)} A{ra} {ra} 0 0 0 {n(x1)} {n(y1)}" fill="none"></path>')
    out.append('</defs>')
    return ''.join(out)


def straps():
    out = []
    # Stahlband
    links = []
    for y in list(range(-10, 150, 24)) + list(range(452, 612, 24)):
        links.append(f'<g><rect x="174" y="{y}" width="72" height="21" rx="1.5" fill="url(#aw-steel-c)" stroke="#6f7b86" stroke-width="0.6"></rect>'
                     f'<rect x="142" y="{y + 12}" width="31" height="21" rx="1.5" fill="url(#aw-steel-s)" stroke="#6f7b86" stroke-width="0.6"></rect>'
                     f'<rect x="247" y="{y + 12}" width="31" height="21" rx="1.5" fill="url(#aw-steel-s)" stroke="#6f7b86" stroke-width="0.6"></rect></g>')
    out.append(f'<g class="lyr" data-l="strap-stahl">{"".join(links)}</g>')
    for sid, grad, stitch, keep, keepst in [('leder-braun', 'aw-l-braun', '#d9c3a5', '#5c3e29', '#3a2617'), ('leder-schwarz', 'aw-l-schwarz', '#8a8f96', '#1d1d20', '#000000')]:
        out.append(f'<g class="lyr" data-l="strap-{sid}">'
                   f'<path d="M141 -10 H279 L277 170 H143 Z M143 430 H277 L279 610 H141 Z" fill="url(#{grad})"></path>'
                   f'<path d="M151 -10 L152 158 M269 -10 L268 158 M152 442 L151 610 M268 442 L269 610" stroke="{stitch}" stroke-width="1.1" stroke-dasharray="6 5" opacity="0.7" fill="none"></path>'
                   f'<rect x="137" y="508" width="146" height="16" rx="1" fill="{keep}" stroke="{keepst}" stroke-width="0.6"></rect></g>')
    grooves = ''.join(f'<line x1="156" x2="264" y1="{y}" y2="{y}" stroke="#0f2034" stroke-width="3" stroke-linecap="round" opacity="0.55"></line>'
                      for y in list(range(4, 150, 18)) + list(range(462, 600, 18)))
    out.append(f'<g class="lyr" data-l="strap-kautschuk"><path d="M139 -10 H281 L279 170 H141 Z M141 430 H279 L281 610 H139 Z" fill="url(#aw-rubber)"></path>{grooves}</g>')
    return ''.join(out)


def lug(side, top=True):
    """Hörner, die aus den Gehäuseecken wachsen (Band dazwischen)."""
    if side == 'l':
        d = [(96, 205), (96, 165), (106, 131), (127, 125), (136, 125), (141, 127), (141, 132), (141, 205)]
    else:
        d = [(324, 205), (324, 165), (314, 131), (293, 125), (284, 125), (279, 127), (279, 132), (279, 205)]
    if not top:
        d = [(x, 600 - y) for x, y in d]
    (x0, y0), (c1x, c1y), (c2x, c2y), (x1, y1), (x2, y2), (qx, qy), (x3, y3), (x4, y4) = d
    return f'M{x0} {y0} C{c1x} {c1y} {c2x} {c2y} {x1} {y1} H{x2} Q{qx} {qy} {x3} {y3} V{y4} Z'


def case_layers(back=False):
    out = []
    knurl = ' '.join(f'M{n(x)} 282 V318' for x in [373, 376.5, 380, 383.5, 387])
    for f in FINISH:
        fid, fill = f['id'], f'url(#aw-case-{f["id"]})'
        parts = [f'<g class="lyr" data-l="finish-{fid}">']
        for x, top in [('l', True), ('r', True), ('l', False), ('r', False)]:
            parts.append(f'<path d="{lug(x, top)}" fill="{fill}" stroke="rgba(0,0,0,0.28)" stroke-width="0.8"></path>')
        parts.append(f'<rect x="361" y="290" width="10" height="20" rx="1.5" fill="{fill}" stroke="rgba(0,0,0,0.3)" stroke-width="0.8"></rect>')
        parts.append(f'<rect x="369" y="279" width="22" height="42" rx="5" fill="{fill}" stroke="rgba(0,0,0,0.32)" stroke-width="0.8"></rect>')
        parts.append(f'<path d="{knurl}" stroke="rgba(0,0,0,0.24)" stroke-width="1"></path>')
        parts.append(f'<path d="{cushion(150, 86, 7)}" fill="{fill}" stroke="rgba(0,0,0,0.32)" stroke-width="1"></path>')
        if f['overlay'] != 'none':
            parts.append(f'<path d="{cushion(150, 86, 7)}" fill="{f["overlay"]}"></path>')
        parts.append(f'<path d="{cushion(141, 79, 6.4)}" fill="url(#aw-facet)" opacity="{f["facet"]}"></path>')
        parts.append(f'<path d="{cushion(141, 79, 6.4)}" fill="none" stroke="{f["bevel"]}" stroke-width="1.2"></path>')
        if not back:
            parts.append(f'<circle cx="{CX}" cy="{CY}" r="134" fill="url(#aw-bezel-{fid})" stroke="rgba(0,0,0,0.3)" stroke-width="1"></circle>')
            parts.append(f'<circle cx="{CX}" cy="{CY}" r="129" fill="none" stroke="{f["bevel"]}" stroke-width="1.4"></circle>')
        else:
            parts.append(f'<path d="{cushion(126, 70, 5.5)}" fill="url(#aw-bezel-{fid})" stroke="rgba(0,0,0,0.28)" stroke-width="0.9"></path>')
            if f['overlay'] != 'none':
                parts.append(f'<path d="{cushion(126, 70, 5.5)}" fill="{f["overlay"]}"></path>')
        parts.append('</g>')
        out.append(''.join(parts))
    return ''.join(out)


def chapter_ring():
    lines = [f'<circle cx="{CX}" cy="{CY}" r="{R_CHAP_O}"></circle>', f'<circle cx="{CX}" cy="{CY}" r="{R_CHAP_I}"></circle>']
    for k in range(12):
        a = 15 + 30 * k
        x0, y0 = pol(R_CHAP_I, a); x1, y1 = pol(R_CHAP_O, a)
        lines.append(f'<line x1="{n(x0)}" y1="{n(y0)}" x2="{n(x1)}" y2="{n(y1)}"></line>')
    nums = []
    for k, rn in enumerate(ROMAN):
        a = 30 * k
        if 4 <= k <= 8:   # untere Hälfte: lesbar von aussen gedreht
            nums.append(f'<text x="{CX}" y="{CY + R_NUM}" transform="rotate({a - 180} {CX} {CY})">{rn}</text>')
        else:
            nums.append(f'<text x="{CX}" y="{CY - R_NUM}" transform="rotate({a} {CX} {CY})">{rn}</text>')
    dots = ''.join(f'<circle cx="{n(pol(121, i * 6)[0])}" cy="{n(pol(121, i * 6)[1])}" r="{0.95 if i % 5 == 0 else 0.6}"></circle>' for i in range(60))
    return (f'<circle cx="{CX}" cy="{CY}" r="124" fill="url(#aw-rehaut)" stroke="rgba(0,0,0,0.35)" stroke-width="0.8"></circle>'
            f'<g fill="#26303a" opacity="0.75">{dots}</g>'), (
            f'<g class="chap" fill="none" stroke-width="1.3">{"".join(lines)}</g>'
            f'<g class="num" font-family="\'Cormorant Garamond\',Georgia,serif" font-weight="600" font-size="15" text-anchor="middle" dominant-baseline="central" letter-spacing="0.5">{"".join(nums)}</g>')


def gear(cx, cy, ro, ri, teeth):
    pts = []
    for i in range(teeth * 2):
        a = i * math.pi / teeth
        r = ro if i % 2 == 0 else ri
        pts.append(f'{n(cx + math.cos(a) * r)},{n(cy + math.sin(a) * r)}')
    return ' '.join(pts)


def tourbillon():
    out = [f'<g class="tb">', f'<circle cx="{CX}" cy="{CY}" r="{R_RING_I}" fill="url(#aw-tb-plate)"></circle>']
    out.append('<g fill="none" stroke="#ffffff" stroke-opacity="0.06" stroke-width="0.6">' + ''.join(f'<circle cx="{CX}" cy="{CY}" r="{r}"></circle>' for r in range(8, 47, 4)) + '</g>')
    out.append(f'<polygon points="{gear(236, 323, 11, 9, 14)}" fill="url(#aw-gold)" opacity="0.85"></polygon><circle cx="236" cy="323" r="2.6" fill="#16191c"></circle>')
    out.append(f'<polygon points="{gear(185, 279, 9, 7.4, 12)}" fill="url(#aw-gold)" opacity="0.7"></polygon><circle cx="185" cy="279" r="2.2" fill="#16191c"></circle>')
    # Unruh mit Spirale
    spiral = []
    for i in range(0, 4 * 24 + 1):
        th = i * math.pi / 12
        r = 4 + th * (15 / (8 * math.pi))
        spiral.append(f'{"M" if i == 0 else "L"}{n(CX + math.cos(th) * r)} {n(CY + math.sin(th) * r)}')
    spokes = ''.join(f'<line x1="{n(pol(5, a)[0])}" y1="{n(pol(5, a)[1])}" x2="{n(pol(30, a)[0])}" y2="{n(pol(30, a)[1])}"></line>' for a in [0, 120, 240])
    out.append(f'<g class="tb-balance"><circle cx="{CX}" cy="{CY}" r="31" fill="none" stroke="url(#aw-gold)" stroke-width="3.4"></circle>'
               f'<circle cx="{CX}" cy="{CY}" r="32.4" fill="none" stroke="#ffffff" stroke-opacity="0.35" stroke-width="0.5"></circle>'
               f'<g stroke="url(#aw-gold)" stroke-width="1.8" stroke-linecap="round">{spokes}</g>'
               f'<path d="{" ".join(spiral)}" fill="none" stroke="#b8c6d6" stroke-width="0.55" opacity="0.8"></path></g>')
    # Käfig mit drei Armen, gebläuten Schrauben und Rubin
    arms = []
    for a in [0, 120, 240]:
        arms.append(f'<g transform="rotate({a} {CX} {CY})">'
                    f'<path d="M{CX - 3.4} {CY - 4} L{CX - 2.4} {CY - 33} L{CX + 2.4} {CY - 33} L{CX + 3.4} {CY - 4} Z" fill="url(#aw-cage-steel)" stroke="rgba(0,0,0,0.35)" stroke-width="0.5"></path>'
                    f'<circle cx="{CX}" cy="{CY - 37}" r="5.8" fill="url(#aw-cage-steel)" stroke="rgba(0,0,0,0.35)" stroke-width="0.5"></circle>'
                    f'<circle cx="{CX}" cy="{CY - 37}" r="3.4" fill="url(#aw-blue)"></circle>'
                    f'<line x1="{CX - 2.4}" y1="{CY - 37}" x2="{CX + 2.4}" y2="{CY - 37}" stroke="#0b1640" stroke-width="0.8"></line></g>')
    out.append(f'<g class="tb-cage"><circle cx="{CX}" cy="{CY}" r="41.5" fill="none" stroke="url(#aw-cage-steel)" stroke-width="1.6" opacity="0.9"></circle>{"".join(arms)}'
               f'<circle cx="{CX}" cy="{CY}" r="6.6" fill="url(#aw-gold)" stroke="rgba(0,0,0,0.3)" stroke-width="0.5"></circle>'
               f'<circle cx="{CX}" cy="{CY}" r="3.4" fill="url(#aw-ruby)"></circle><circle cx="{CX - 1.1}" cy="{CY - 1.2}" r="0.9" fill="#ffffff" opacity="0.7"></circle></g>')
    # Ring um die Öffnung mit Côtes circulaires
    rings = ''.join(f'<circle cx="{CX}" cy="{CY}" r="{n(r)}" stroke="{"#ffffff" if i % 2 else "#000000"}" stroke-opacity="{0.14 if i % 2 else 0.07}"></circle>'
                    for i, r in enumerate([48.8 + j * 1.15 for j in range(10)]))
    out.append(f'<circle cx="{CX}" cy="{CY}" r="{(R_RING_O + R_RING_I) / 2}" fill="none" stroke="url(#aw-tb-ring)" stroke-width="{R_RING_O - R_RING_I}"></circle>'
               f'<g fill="none" stroke-width="0.45">{rings}</g>'
               f'<circle cx="{CX}" cy="{CY}" r="{R_RING_I + 0.4}" fill="none" stroke="#000000" stroke-opacity="0.55" stroke-width="1.2"></circle>'
               f'<circle cx="{CX}" cy="{CY}" r="{R_RING_O}" fill="none" stroke="#ffffff" stroke-opacity="0.4" stroke-width="0.8"></circle>'
               f'<circle cx="{CX}" cy="{CY}" r="{R_RING_O + 0.9}" fill="none" stroke="#000000" stroke-opacity="0.35" stroke-width="0.8"></circle>')
    out.append('</g>')
    return ''.join(out)


def hands():
    out = []
    for h in HANDS:
        out.append(f'<g class="lyr lyr-h" data-l="hands-{h["id"]}">'
                   f'<g transform="rotate(305 {CX} {CY})"><path class="ha" d="{h["hl"]}"></path><path class="hb" d="{h["hr"]}"></path></g>'
                   f'<g transform="rotate(60 {CX} {CY})"><path class="ha" d="{h["ml"]}"></path><path class="hb" d="{h["mr"]}"></path></g></g>')
    return ''.join(out)


def front(kind):
    rehaut, chap = chapter_ring()
    if kind == 'dc':
        dial_text = ("<text class=\"dial-text\" text-anchor=\"middle\" font-family=\"'Source Sans 3',sans-serif\" font-weight=\"600\" font-size=\"{{ dialFs }}\" letter-spacing=\"1.2\">"
                     "<textPath href=\"#aw-dialarc\" startOffset=\"50%\">{{ dialUpper }}</textPath></text>")
        glow = f'<circle ref="{{{{ glowRef }}}}" cx="{CX}" cy="{CY}" r="90" fill="url(#aw-glow)" style="opacity:0;transition:opacity 300ms"></circle>'
    else:
        dial_text = ("<text id=\"dial-text\" class=\"dial-text\" text-anchor=\"middle\" font-family=\"'Source Sans 3',sans-serif\" font-weight=\"600\" font-size=\"12\" letter-spacing=\"1.2\">"
                     "<textPath id=\"dial-text-path\" href=\"#aw-dialarc\" startOffset=\"50%\"></textPath></text>")
        glow = f'<circle id="glow" cx="{CX}" cy="{CY}" r="90" fill="url(#aw-glow)"></circle>'
    dials = ''.join(f'<circle class="lyr" data-l="dial-{d["id"]}" cx="{CX}" cy="{CY}" r="{R_DIAL}" fill="url(#aw-dial-{d["id"]})"></circle>' for d in DIAL)
    return ('<svg viewBox="0 0 420 600" width="100%" height="100%" aria-hidden="true" style="display:block;overflow:visible">'
            + defs()
            + f'<ellipse cx="214" cy="312" rx="176" ry="176" fill="url(#aw-shadow)"></ellipse>'
            + straps() + case_layers() + rehaut
            + f'<g>{dials}</g>'
            + f'<circle class="grain" cx="{CX}" cy="{CY}" r="{R_DIAL}" fill="url(#aw-grain)"></circle>'
            + f'<circle cx="{CX}" cy="{CY}" r="{R_DIAL}" fill="url(#aw-vignette)"></circle>'
            + chap
            + '<image class="logo-w" href="assets/logo/atelier-w-logo-white.svg" x="193" y="208" width="34" height="23"></image>'
            + '<image class="logo-b" href="assets/logo/atelier-w-logo.svg" x="193" y="208" width="34" height="23"></image>'
            + dial_text + hands() + tourbillon()
            + f'<g clip-path="url(#aw-dialclip)" style="pointer-events:none"><ellipse cx="168" cy="226" rx="120" ry="72" fill="url(#aw-glass)" transform="rotate(-24 168 226)"></ellipse>{glow}</g>'
            + '</svg>')


def back(kind):
    screws = []
    for a in [45, 135, 225, 315]:
        x, y = pol(124, a)
        s = math.radians(a + 35)
        screws.append(f'<g><circle cx="{n(x)}" cy="{n(y)}" r="5.5" fill="rgba(0,0,0,0.16)" stroke="rgba(0,0,0,0.35)" stroke-width="0.6"></circle>'
                      f'<line x1="{n(x - math.cos(s) * 4)}" y1="{n(y - math.sin(s) * 4)}" x2="{n(x + math.cos(s) * 4)}" y2="{n(y + math.sin(s) * 4)}" stroke="rgba(0,0,0,0.5)" stroke-width="1.1"></line></g>')
    if kind == 'dc':
        eng = ('<sc-if value="{{ engEmpty }}" hint-placeholder-val="{{ true }}">'
               "<text class=\"eng-empty\" x=\"210\" y=\"306\" text-anchor=\"middle\" font-family=\"'Cormorant Garamond',Georgia,serif\" font-style=\"italic\" font-size=\"22\">Eure Gravur</text></sc-if>"
               '<sc-for list="{{ engLines }}" as="e" hint-placeholder-count="0"><g>'
               "<text class=\"eng-hi\" x=\"210.7\" y=\"{{ e.y1 }}\" text-anchor=\"middle\" font-family=\"'Source Sans 3',sans-serif\" font-weight=\"500\" font-size=\"{{ engFs }}\" letter-spacing=\"1\">{{ e.t }}</text>"
               "<text class=\"eng-main\" x=\"210\" y=\"{{ e.y }}\" text-anchor=\"middle\" font-family=\"'Source Sans 3',sans-serif\" font-weight=\"500\" font-size=\"{{ engFs }}\" letter-spacing=\"1\">{{ e.t }}</text>"
               '</g></sc-for>')
    else:
        eng = ("<text id=\"eng-empty\" class=\"eng-empty\" x=\"210\" y=\"306\" text-anchor=\"middle\" font-family=\"'Cormorant Garamond',Georgia,serif\" font-style=\"italic\" font-size=\"22\">Eure Gravur</text>"
               '<g id="eng-lines"></g>')
    return ('<svg viewBox="0 0 420 600" width="100%" height="100%" aria-hidden="true" style="display:block;overflow:visible">'
            + f'<ellipse cx="206" cy="312" rx="176" ry="176" fill="url(#aw-shadow)"></ellipse>'
            + straps()
            + f'<g transform="matrix(-1 0 0 1 420 0)">{case_layers(back=True)}</g>'
            + f'<circle cx="{CX}" cy="{CY}" r="104" fill="none" stroke="rgba(0,0,0,0.22)" stroke-width="1"></circle>'
            + f'<circle cx="{CX}" cy="{CY}" r="103" fill="none" stroke="rgba(255,255,255,0.35)" stroke-width="1" transform="translate(0.8 0.8)"></circle>'
            + f'<circle cx="{CX}" cy="{CY}" r="96" fill="rgba(0,0,0,0.04)" stroke="rgba(0,0,0,0.2)" stroke-width="0.8"></circle>'
            + ''.join(screws) + eng + '</svg>')


def css():
    rules = []
    for name, arr in [('finish', FINISH), ('dial', DIAL), ('hands', HANDS), ('strap', STRAP)]:
        rules += [f'#cfg[data-{name}="{o["id"]}"] [data-l="{name}-{o["id"]}"]' for o in arr]
    return ('''/* ── Konfigurator-Modell: Kissengehäuse mit Tourbillon ── */
.lyr{opacity:0;transition:opacity 320ms cubic-bezier(0.22,1,0.36,1)}
.lyr-h{transition:opacity 300ms cubic-bezier(0.2,0.8,0.2,1)}
''' + ',\n'.join(rules) + '''{opacity:1}
.grain{opacity:0.5}
#cfg[data-light] .grain{opacity:0.32}
.chap{stroke:#e3e9ee;transition:stroke 320ms}
#cfg[data-light] .chap{stroke:#7d8a97}
.num{fill:#f1f4f6;stroke:rgba(10,18,28,0.35);stroke-width:0.4;paint-order:stroke;transition:fill 320ms}
#cfg[data-light] .num{fill:#1f2a36;stroke:rgba(255,255,255,0.4)}
.logo-w{opacity:1;transition:opacity 320ms}
.logo-b{opacity:0;transition:opacity 320ms}
#cfg[data-light] .logo-w{opacity:0}
#cfg[data-light] .logo-b{opacity:1}
.dial-text{fill:#f3f0e8;transition:fill 320ms}
#cfg[data-light] .dial-text{fill:#1c1e22}
.ha,.hb{stroke:rgba(10,18,28,0.55);stroke-width:0.6;stroke-linejoin:round}
.ha{fill:#f4f6f8;transition:fill 320ms}
.hb{fill:#b9c3cc;transition:fill 320ms}
#cfg[data-light] .ha{fill:#3a4652}
#cfg[data-light] .hb{fill:#101820}
.eng-main,.eng-empty{fill:#29323a}
.eng-hi{fill:rgba(255,255,255,0.75)}
#cfg[data-finish="pvd"] .eng-main,#cfg[data-finish="pvd"] .eng-empty{fill:#b9c3cc}
#cfg[data-finish="pvd"] .eng-hi{fill:rgba(0,0,0,0.6)}
.eng-empty{opacity:0.45}
/* Tourbillon: Käfig dreht in 60 s, Unruh schwingt (nur Transform) */
.tb-cage{transform-origin:210px 300px;animation:aw-cage 60s linear infinite}
.tb-balance{transform-origin:210px 300px;animation:aw-balance 0.42s ease-in-out infinite alternate}
@keyframes aw-cage{to{transform:rotate(360deg)}}
@keyframes aw-balance{from{transform:rotate(-38deg)}to{transform:rotate(38deg)}}
.is-paused .tb-cage,.is-paused .tb-balance{animation-play-state:paused}
@media (prefers-reduced-motion: reduce){.tb-cage,.tb-balance{animation:none}}
''')


if __name__ == '__main__':
    import sys, json
    json.dump({'front_dc': front('dc'), 'back_dc': back('dc'), 'front_static': front('static'), 'back_static': back('static'), 'css': css()}, open(sys.argv[1], 'w'), ensure_ascii=False)
    print('ok', len(front('static')), len(back('static')))
