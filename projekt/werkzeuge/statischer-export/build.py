#!/usr/bin/env python3
"""Baut die Atelier-W-Website als statisches Paket ohne Design-Laufzeit.

Quelle: die .dc.html-Seiten des Design-Projekts. Ergebnis: reines HTML/CSS/JS in OUT.
"""
import math, os, re, shutil, sys, html as H

S = os.path.dirname(os.path.abspath(__file__))
P = sys.argv[1]          # project/ Ordner des Design-Projekts
OUT = sys.argv[2]        # Zielordner
FONTS = sys.argv[3]      # entpackte @fontsource-Pakete

def rd(p): return open(p, encoding='utf-8').read()

def rep(s, old, new, n=1):
    c = s.count(old)
    assert c == n, f'erwartet {n}x, gefunden {c}x: {old[:140]!r}'
    return s.replace(old, new)

def cut(s, start, end):
    i = s.index(start); j = s.index(end, i) + len(end)
    return s[:i], s[i:j], s[j:]

def block_end(s, i, tag):
    """Index hinter dem passenden </tag> zum <tag ...> an Position i (verschachtelt)."""
    depth, k = 0, i
    rx = re.compile(r'<(/?)' + tag + r'\b')
    for m in rx.finditer(s, i):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return s.index('>', m.start()) + 1
    raise ValueError(tag)

def replace_block(s, start_marker, tag, new, n=1):
    for _ in range(n):
        i = s.index(start_marker)
        j = block_end(s, i, tag)
        s = s[:i] + new + s[j:]
    assert start_marker not in s, start_marker
    return s

# ───────────────────────── Daten (wie im Konfigurator-Script) ─────────────────────────
sys.path.insert(0, os.path.join(S, '..', 'watch'))
import watch_svg as WATCH
FINISH, DIAL, HANDS, STRAP = WATCH.FINISH, WATCH.DIAL, WATCH.HANDS, WATCH.STRAP
DEFAULT = dict(finish='gebuerstet', dial='blau', hands='dauphine', strap='stahl')
NAV = [('anlaesse', 'Anlässe'), ('ablauf', 'Ablauf'), ('konfigurator', 'Konfigurator'), ('atelier', 'Atelier'), ('materialien', 'Materialien'), ('beispiele', 'Beispiele')]
STEPS = ['Euer Anlass', 'Gestaltung & Wünsche', 'Kontakt', 'Prüfen']
FAQ = [
    ('Gibt es eine Mindestmenge?', 'Beschreibt eure gewünschte Stückzahl in der Anfrage – auch wenn es um eine einzelne Uhr geht. Welche Umsetzung möglich ist und ob eine Mindestmenge gilt, klärt das Atelier mit euch.'),
    ('Sind Serien für Vereine und Firmen möglich?', 'Die Gestaltung kann auf eine gemeinsame Serie ausgerichtet werden. Logo und Grundform verbinden die Uhren; Namen, Daten oder Funktionen können im Entwurf individuell berücksichtigt werden. Möglichkeiten und Stückzahl werden persönlich abgestimmt.'),
    ('Wie lange dauert die Umsetzung?', 'Nennt euren Wunschtermin in der Anfrage. Der Zeitbedarf hängt von Gestaltung, Ausführung und Stückzahl ab. Einen verbindlichen Termin nennt das Atelier nach der Klärung eures Vorhabens.'),
    ('Was lässt sich gravieren?', 'Text, Datum, Initialen oder ein Emblem können Ausgangspunkt sein. Der Gehäuseboden bietet mehr Raum; auf dem Zifferblatt wirkt ein kurzes Zeichen oft stärker. Lesbarkeit und technische Umsetzung werden im Entwurf geprüft.'),
    ('Welche Logo-Datei ist geeignet?', 'Am besten eine Vektordatei wie SVG oder PDF. Ein hochauflösendes PNG mit transparentem Hintergrund kann ebenfalls als Vorlage dienen. Falls ihr nur eine andere Datei habt, erwähnt das in der Nachricht.'),
    ('Wie erhalte ich eine Offerte?', 'Über «Uhr anfragen» beschreibt ihr Anlass und Wünsche. Gestaltung und Stückzahl bilden die Grundlage für die persönliche Offerte. Diese Website ist kein Shop. In der vorliegenden Demo wird keine Anfrage versendet.'),
]
GALLERY = [
    dict(id='img-g-club', src='club-4x5', k='Verein', t='Wappen auf marineblauem Zifferblatt', ratio='4/5', alt='Blaue Uhr mit kleinem Fussballwappen auf marineblauem Zifferblatt'),
    dict(id='img-g-company', src='company-1x1', k='Unternehmen', t='Signet und Gravur «25 Jahre»', ratio='1/1', alt='Uhr mit Firmensignet, daneben ein Gehäuseboden mit der Gravur «25 Jahre»'),
    dict(id='img-g-private', src='private-4x5', k='Privat', t='Bodengravur «L + M, 14.06.2026»', ratio='4/5', alt='Gehäuseboden mit der Gravur «L + M» und dem Datum 14.06.2026'),
    dict(id='img-g-caseback', src='caseback-1x1', k='Gehäuseboden', t='Emblem mit Bergen und Wasser', ratio='1/1', alt='Runder Stahlboden mit graviertem Emblem aus Bergen und Wasser und sichtbaren Schrauben'),
    dict(id='img-g-packaging', src='packaging-4x5', k='Etui', t='Marineblau, elfenbeinfarbenes Kissen', ratio='4/5', alt='Stahlarmbanduhr in einem marineblauen Etui auf elfenbeinfarbenem Kissen'),
    dict(id='img-g-sketch', src='sketch-1x1', k='Entwurf', t='Skizze, Gehäuse, Zifferblatt', ratio='1/1', alt='Entwurfsskizze einer Uhr mit losem Gehäuse, Zifferblatt und Farbproben'),
]
IMG_SIZES = {
    'img-hero': '(min-width: 1000px) 46vw, 100vw',
    'img-club-story': '(min-width: 1000px) 56vw, 100vw',
    'img-company-story': '(min-width: 1000px) 48vw, 100vw',
    'img-private-story': '(min-width: 1000px) 56vw, 100vw',
    'img-sketch-process': '(min-width: 900px) 380px, 100vw',
    'img-atelier': '(min-width: 1000px) 56vw, 100vw',
    'img-dials': '(min-width: 960px) 50vw, 100vw',
    'img-materials': '(min-width: 960px) 50vw, 100vw',
}
GALLERY_SIZES = '(min-width: 1080px) 33vw, (min-width: 720px) 50vw, 100vw'

ARROW = '<svg width="16" height="10" viewBox="0 0 16 10" fill="none" stroke="currentColor" stroke-width="1.3" aria-hidden="true"><path d="M0 5h14M10 1l4 4-4 4"></path></svg>'

# Anfangswerte für Textstellen und Bedingungen (entsprechen dem Startzustand)
TXT0 = {'viewLabel': 'Zifferblatt', 'cfgLine': 'Gebürstet · Metallblau · Dauphine · Stahl', 'announce': '',
        'dialCount': '0 / 20', 'engCount': '0 / 42', 'stepOf': 'Schritt 1 von 4', 'fileStatus': 'Keine Datei gewählt',
        'msgCount': '0 / 2000', 'cfgFull': '', 'formLive': '', 'cfgNotice': '', 'fileErr': '',
        'er.anlass': '', 'er.kundentyp': '', 'er.stueck': '', 'er.name': '', 'er.email': ''}
IF0 = {'offerBack': False, 'confirmReset': False, 'notDone': True, 'done': False, 'showErrSummary': False,
       'er.anlass': False, 'er.kundentyp': False, 'er.stueck': False, 'er.name': False, 'er.email': False,
       'adopted': False, 'notAdopted': True, 'hasFile': False, 'fileErr': False,
       'canBack': False, 'notLast': True, 'isLast': False}

# ───────────────────────── generische Umwandlungen ─────────────────────────
HOVER, FOCUS, CSS_EXTRA = {}, {}, []

def tx_sc_if(s):
    def f(m):
        name = m.group(1)
        assert name in IF0, name
        return f'<div data-if="{name}" style="display:contents"' + ('' if IF0[name] else ' hidden') + '>'
    s = re.sub(r'<sc-if value="\{\{ ([\w.]+) \}\}" hint-placeholder-val="\{\{ (?:true|false) \}\}">', f, s)
    return s.replace('</sc-if>', '</div>')

def tx_text_holes(s):
    assert not re.search(r'="[^"]*\{\{', s), re.search(r'.{80}="[^"]*\{\{.{60}', s).group(0)
    def f(m):
        k = m.group(1); assert k in TXT0, k
        return f'<span data-t="{k}">{H.escape(TXT0[k])}</span>'
    return re.sub(r'\{\{ ([\w.]+) \}\}', f, s)

def tx_strip_bindings(s):
    s = re.sub(r'\s+on[A-Z]\w*="\{\{[^}]*\}\}"', '', s)
    s = re.sub(r'\s+ref="\{\{[^}]*\}\}"', '', s)
    return s

def tx_generic(s):
    # Pseudo-Klassen (Hover/Fokus) → Attribut-Selektoren mit Media Queries
    def hv(m):
        css = m.group(1)
        tail = s_ref[0][m.end():m.end() + 400]
        back_arrow = re.match(r'[^>]*><svg', tail) is not None  # Pfeil steht vor dem Text
        if css not in HOVER:
            HOVER[css] = (len(HOVER), back_arrow)
        return f'data-hv="{HOVER[css][0]}"'
    s_ref = [s]
    s = re.sub(r'style-hover="([^"]*)"', hv, s)
    def fc(m):
        css = m.group(1)
        FOCUS.setdefault(css, len(FOCUS))
        return f'data-fc="{FOCUS[css]}"'
    s = re.sub(r'style-focus="([^"]*)"', fc, s)
    # Bild-Slots → normale <img>, Rahmen mit Rundung
    def img(m):
        iid, alt, name = m.group(1), m.group(2), m.group(3)
        sizes = IMG_SIZES.get(iid, GALLERY_SIZES)
        hero = iid == 'img-hero'
        load = 'fetchpriority="high" decoding="async"' if hero else 'loading="lazy" decoding="async"'
        return (f'<img src="assets/img/{name}.webp" srcset="assets/img/{name}-720.webp 720w, assets/img/{name}.webp 1440w" '
                f'sizes="{sizes}" alt="{alt}" {load} style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block">')
    s, n = re.subn(r'<image-slot id="([^"]+)" role="img" aria-label="([^"]*)" src="assets/img/([\w-]+)\.webp" shape="rect" placeholder="[^"]*" style="position:absolute;inset:0;width:100%;height:100%"></image-slot>', img, s)
    s = s.replace('<div style="position:relative;aspect-ratio:', '<div class="ph-frame" style="position:relative;aspect-ratio:')
    # camelCase-Attribute → HTML
    for a in ['tabIndex', 'maxLength', 'autoComplete', 'inputMode']:
        s = s.replace(f' {a}=', f' {a.lower()}=')
    # Links auf Seiten
    s = s.replace('href="Atelier W.dc.html"', 'href="index.html"').replace('href="Impressum.dc.html"', 'href="impressum.html"').replace('href="Datenschutz.dc.html"', 'href="datenschutz.html"')
    for bad in ['{{', '<sc-', 'style-hover', 'style-focus', 'image-slot', '.dc.html', 'onClick=', 'onChange=', ' ref=']:
        assert bad not in s, (bad, s[s.index(bad) - 120:s.index(bad) + 120])
    return s

# ───────────────────────── Header (statisch, beide Varianten) ─────────────────────────
def header_html(index=True):
    items = ''.join(f'<li><a href="#{i}" data-nav="{i}">{l}<span class="nav-line" aria-hidden="true"></span></a></li>' for i, l in NAV)
    mitems = ''.join(
        f'<li style="border-bottom:1px solid rgba(197,212,228,0.18)"><a href="#{i}" style="display:flex;justify-content:space-between;align-items:center;padding:18px 0;color:#f3f0e8;text-decoration:none;font-family:\'Cormorant Garamond\',Palatino,Georgia,serif;font-size:30px;font-weight:500">{l}{ARROW}</a></li>\n          '
        for i, l in NAV)
    return f'''<header class="hd" data-dark="">
  <div class="hd-in">
    <a class="brand" href="#top" aria-label="Atelier W – zum Seitenanfang">
      <img src="assets/logo/atelier-w-logo-white.svg" alt="Atelier W" width="80" height="54">
    </a>
    <nav class="nav-wide hd-nav" aria-label="Hauptnavigation">
      <ul class="hd-links">{items}</ul>
      <a class="hd-cta" href="#anfrage"><span>Uhr anfragen</span>{ARROW}</a>
    </nav>
    <button class="nav-narrow hd-menu" type="button" id="menu-btn" aria-expanded="false" aria-controls="aw-menu">
      <span id="menu-label">Menü</span>
      <svg width="22" height="14" viewBox="0 0 22 14" fill="none" stroke="currentColor" stroke-width="1.3" aria-hidden="true"><path id="menu-icon" d="M0 2h22M0 7h22M0 12h22"></path></svg>
    </button>
  </div>
  <span class="hd-edge" aria-hidden="true"></span>
  <div id="aw-menu" hidden style="position:fixed;top:var(--hd);left:0;right:0;bottom:0;background:#14283f;overflow-y:auto;overscroll-behavior:contain;padding:32px clamp(20px,4.5vw,64px) calc(32px + env(safe-area-inset-bottom))">
    <nav aria-label="Mobile Navigation">
      <ul style="list-style:none;margin:0;padding:0;display:flex;flex-direction:column">
          {mitems}</ul>
      <a href="#anfrage" style="margin-top:32px;display:flex;justify-content:center;align-items:center;min-height:52px;background:#f3f0e8;color:#14283f;text-decoration:none;font-weight:600;font-size:16px;border-radius:2px">Uhr anfragen</a>
    </nav>
  </div>
</header>'''

# ───────────────────────── Konfigurator ─────────────────────────
def num(v):
    r = round(v, 3)
    return str(int(r)) if r == int(r) else repr(r)

def expand(s, lst, var, items, n):
    """Ersetzt <sc-for list="{{ lst }}" as="var"> … </sc-for> (n Vorkommen) durch die Wiederholungen."""
    for _ in range(n):
        start = f'<sc-for list="{{{{ {lst} }}}}" as="{var}"'
        i = s.index(start)
        j = block_end(s, i, 'sc-for')
        inner = s[s.index('>', i) + 1:j - len('</sc-for>')]
        out = []
        for it in items:
            x = inner
            if isinstance(it, dict):
                for k, v in it.items():
                    x = x.replace(f'{{{{ {var}.{k} }}}}', str(v))
            else:
                x = x.replace(f'{{{{ {var} }}}}', str(it))
            assert '{{ ' + var + '.' not in x and '{{ ' + var + ' }}' not in x, x[:200]
            out.append(x.strip('\n'))
        s = s[:i] + '\n'.join(out) + s[j:]
    assert f'list="{{{{ {lst} }}}}"' not in s
    return s

def konf_html(t):
    t = rep(t, '<div id="cfg" data-finish="{{ cfgData.finish }}" data-dial="{{ cfgData.dial }}" data-hands="{{ cfgData.hands }}" data-strap="{{ cfgData.strap }}" data-light="{{ cfgData.light }}" style="display:flex;flex-wrap:wrap;border:1px solid rgba(28,30,34,0.14)">',
            '<div id="cfg" data-finish="gebuerstet" data-dial="blau" data-hands="dauphine" data-strap="stahl" data-view="front" style="display:flex;flex-wrap:wrap;border:1px solid rgba(28,30,34,0.14)">')
    t = rep(t, '<div style="position:{{ stagePos }};top:{{ stageTop }};padding:', '<div class="stage-inner" style="padding:')
    for v, lab, pressed in [('Front', 'front', 'true'), ('Back', 'back', 'false')]:
        k = 'f' if v == 'Front' else 'b'
        t = rep(t, f'<button type="button" aria-pressed="{{{{ is{v} }}}}" onClick="{{{{ show{v} }}}}" style=',
                f'<button type="button" id="view-{lab}" class="vbtn" aria-pressed="{pressed}" style=')
        t = rep(t, f'background:{{{{ vbtn.{k}Bg }}}};color:{{{{ vbtn.{k}Fg }}}};', '')
    desc = 'Skizze der Uhr, Ansicht Zifferblatt: Gehäuse Gebürstet, Zifferblatt Metallblau, Zeiger Dauphine, Band Stahl. Zifferblatt-Text: kein Text. Gravur: keine Gravur.'
    t = rep(t, '<div role="img" aria-label="{{ desc }}"', f'<div id="watch-img" role="img" aria-label="{desc}"')
    t = rep(t, '<div ref="{{ stageRef }}" style="position:relative;width:{{ stageW }};aspect-ratio:7/10;', '<div class="watch-box" style="position:relative;aspect-ratio:7/10;')
    t = rep(t, '<div style="position:absolute;inset:0;transform-style:preserve-3d;transform:{{ flipT }};', '<div class="flip" style="position:absolute;inset:0;transform-style:preserve-3d;')
    t = rep(t, '<div onMouseEnter="{{ glowEnter }}" onMouseMove="{{ glowMove }}" onMouseLeave="{{ glowLeave }}" style="position:absolute;inset:0;backface-visibility:hidden;-webkit-backface-visibility:hidden;visibility:{{ faceF }};',
            '<div id="face-front" class="face-front" style="position:absolute;inset:0;backface-visibility:hidden;-webkit-backface-visibility:hidden;')
    t = rep(t, 'transform:rotateY(180deg);visibility:{{ faceB }};', 'transform:rotateY(180deg);')
    t = rep(t, '<div style="position:absolute;inset:0;backface-visibility:hidden;-webkit-backface-visibility:hidden;transform:rotateY(180deg);',
            '<div class="face-back" style="position:absolute;inset:0;backface-visibility:hidden;-webkit-backface-visibility:hidden;transform:rotateY(180deg);')
    # Uhren-SVG (Vorder- und Rückseite) durch die statische Variante des Modells ersetzen
    i = t.index('<svg viewBox="0 0 420 600"'); j = block_end(t, i, 'svg'); t = t[:i] + WATCH.front('static') + t[j:]
    i = t.index('<svg viewBox="0 0 420 600"', i + 10); j = block_end(t, i, 'svg'); t = t[:i] + WATCH.back('static') + t[j:]
    # Optionsgruppen
    groups = [('Gehäuse', 'finish', FINISH), ('Zifferblatt', 'dial', DIAL), ('Zeiger', 'hands', HANDS), ('Band', 'strap', STRAP)]
    gh = []
    for legend, name, arr in groups:
        opts = []
        for o in arr:
            chk = DEFAULT[name] == o['id']
            icon = (f'<span aria-hidden="true" style="flex:none;width:22px;height:22px;border-radius:50%;background:{o["sw"]};box-shadow:inset 0 0 0 1px rgba(28,30,34,0.25)"></span>'
                    if 'sw' in o else
                    f'<svg aria-hidden="true" width="10" height="28" viewBox="0 0 12 40" style="flex:none;fill:#28496f"><path d="{o["icon"]}"></path></svg>')
            opts.append(f'''<label class="opt{' is-checked' if chk else ''}" style="position:relative;flex:1 1 128px;min-width:0;display:flex;align-items:center;gap:10px;min-height:52px;padding:10px 14px;border-width:1px;border-style:solid;border-radius:2px;cursor:pointer;transition:border-color 200ms,background 200ms" style-hover="border-color:#1c1e22">
                  <input type="radio" id="opt-{name}-{o['id']}" name="{name}" value="{o['id']}"{' checked' if chk else ''} style="position:absolute;inset:0;width:100%;height:100%;margin:0;appearance:none;-webkit-appearance:none;background:transparent;border:0;border-radius:2px;cursor:pointer">
                  {icon}
                  <span class="opt-t" style="font-size:15px;line-height:1.25;color:#1c1e22">{o['label']}</span>
                  <svg class="opt-ck" aria-hidden="true" width="14" height="10" viewBox="0 0 14 10" fill="none" stroke="#1f3a5f" stroke-width="1.5" style="margin-left:auto;flex:none"><path d="M1 5l4 4 8-8"></path></svg>
                </label>''')
        gh.append(f'''<fieldset id="grp-{name}" style="margin:0;padding:0;border:0;min-width:0;scroll-margin-top:calc(var(--hd) + 24px)">
            <legend style="padding:0;margin-bottom:12px;font-size:13px;font-weight:600;letter-spacing:0.12em;text-transform:uppercase;color:#28496f">{legend}</legend>
            <div style="display:flex;flex-wrap:wrap;gap:8px">
                {chr(10).join(opts)}
            </div>
          </fieldset>''')
    i = t.index('<sc-for list="{{ groups }}"'); j = block_end(t, i, 'sc-for')
    t = t[:i] + '\n        '.join(gh) + t[j:]
    # Eingaben und Aktionen
    t = rep(t, ' value="{{ dialText }}"', '')
    t = rep(t, ' value="{{ engraving }}"', '')
    t = rep(t, '<a href="#anfrage" onClick="{{ toLogo }}"', '<a href="#anfrage" data-js="to-logo"')
    t = rep(t, '<button type="button" onClick="{{ viewEngraving }}"', '<button type="button" id="offer-back"')
    t = rep(t, '<button type="button" onClick="{{ adopt }}"', '<button type="button" id="adopt"')
    t = rep(t, '<button type="button" ref="{{ resetYesRef }}" onClick="{{ doReset }}"', '<button type="button" id="reset-yes"')
    t = rep(t, '<button type="button" onClick="{{ cancelReset }}"', '<button type="button" id="reset-no"')
    t = rep(t, '<button type="button" ref="{{ resetBtnRef }}" onClick="{{ askReset }}"', '<button type="button" id="reset-btn"')
    t = rep(t, '<p aria-live="polite" style="position:absolute;', '<p id="cfg-announce" aria-live="polite" style="position:absolute;')
    t = tx_sc_if(t)
    t = tx_strip_bindings(t)
    t = tx_text_holes(t)
    return t

# ───────────────────────── Anfrage ─────────────────────────
def anfrage_html(t):
    t = rep(t, '<form noValidate="{{ true }}" onSubmit="{{ preventSubmit }}" aria-labelledby="{{ stepHeadId }}"', '<form id="aw-form" novalidate aria-labelledby="step-h-1"')
    t = rep(t, '<span style="position:absolute;inset:0;background:#1f3a5f;transform-origin:left;transform:{{ progressT }};', '<span id="progress-bar" style="position:absolute;inset:0;background:#1f3a5f;transform-origin:left;transform:scaleX(0.25);')
    lis = '\n                '.join(f'<li class="step-li" data-stepnum="{n}"{" aria-current=\"step\"" if n == 1 else ""} style="font-size:14px">{n}. {H.escape(s)}</li>' for n, s in enumerate(STEPS, 1))
    i = t.index('<sc-for list="{{ stepNames }}"'); j = block_end(t, i, 'sc-for'); t = t[:i] + lis + t[j:]
    t = rep(t, '<div id="err-summary" tabIndex="-1"', '<div id="err-summary" tabIndex="-1"')
    for n in range(1, 5):
        t = rep(t, f'<div hidden="{{{{ hide.s{n} }}}}" style="flex-direction:column;gap:24px;display:{{{{ disp.s{n} }}}}">',
                f'<div data-step="{n}"' + ('' if n == 1 else ' hidden') + ' style="display:flex;flex-direction:column;gap:24px">')
    for k in ['anlass', 'kundentyp', 'stueck', 'name', 'email']:
        db = ' aria-describedby="h-stueck"' if k == 'stueck' else ''
        t = rep(t, f' aria-invalid="{{{{ inv.{k} }}}}" aria-describedby="{{{{ db.{k} }}}}"', f' aria-invalid="false"{db}')
        t = rep(t, f'border:1px solid {{{{ bd.{k} }}}};', 'border:1px solid #7d848c;')
    for k in ['anlass', 'kundentyp', 'termin', 'budget', 'nachricht', 'name', 'email', 'tel']:
        t = rep(t, f' value="{{{{ f.{k} }}}}"', '')
    t = rep(t, ' value="{{ f.stueck }}"', ' value="1"')
    t = rep(t, '<button type="button" onClick="{{ removeFile }}"', '<button type="button" id="f-logo-remove"')
    t = rep(t, '<sc-if value="{{ fileErr }}" hint-placeholder-val="{{ false }}"><p role="alert"', '<sc-if value="{{ fileErr }}" hint-placeholder-val="{{ false }}"><p id="f-logo-err" role="alert"')
    # Review-Listen erzeugt app.js
    i = t.index('<sc-for list="{{ review }}"'); j = block_end(t, i, 'sc-for'); t = t[:i] + '<div data-review="step" style="display:contents"></div>' + t[j:]
    i = t.index('<sc-for list="{{ review }}"'); j = block_end(t, i, 'sc-for'); t = t[:i] + '<div data-review="done" style="display:contents"></div>' + t[j:]
    t = rep(t, '<button type="button" onClick="{{ back }}"', '<button type="button" id="btn-back"')
    t = rep(t, '<button type="button" onClick="{{ next }}"', '<button type="button" id="btn-next"')
    t = rep(t, '<button type="button" onClick="{{ finish }}"', '<button type="button" id="btn-finish"')
    t = rep(t, '<button type="button" onClick="{{ editAll }}"', '<button type="button" id="btn-edit-all"')
    t = rep(t, '<p aria-live="polite" style="position:absolute;', '<p id="form-live" aria-live="polite" style="position:absolute;')
    t = rep(t, '<aside aria-label="Eure Konfiguration" style="flex:4 1 300px;min-width:0;position:{{ asidePos }};top:calc(var(--hd) + 24px);', '<aside class="cfg-aside" aria-label="Eure Konfiguration" style="flex:4 1 300px;min-width:0;')
    t = rep(t, 'fill="{{ mini.strap }}"', 'id="mini-strap" fill="#b8c2ca"')
    t = rep(t, 'fill="{{ mini.case }}"', 'id="mini-case" fill="#c5ced6"')
    t = rep(t, 'fill="{{ mini.dial }}"', 'id="mini-dial" fill="#2e5a88"')
    t = rep(t, 'stroke="{{ mini.hand }}"', 'class="mini-hand" stroke="#f3f0e8"', 2)
    i = t.index('<sc-for list="{{ cfgRows }}"'); j = block_end(t, i, 'sc-for'); t = t[:i] + t[j:]
    t = rep(t, '<dl style="margin:0;flex:1;min-width:0;display:grid;grid-template-columns:minmax(0,auto) minmax(0,1fr);gap:6px 14px">', '<dl id="cfg-rows" style="margin:0;flex:1;min-width:0;display:grid;grid-template-columns:minmax(0,auto) minmax(0,1fr);gap:6px 14px">')
    t = tx_sc_if(t)
    t = tx_strip_bindings(t)
    t = tx_text_holes(t)
    return t

# ───────────────────────── Galerie / FAQ ─────────────────────────
def gallery_html():
    out = []
    for g in GALLERY:
        out.append(f'''<li>
          <figure style="margin:0;display:flex;flex-direction:column;gap:12px">
            <div style="position:relative;aspect-ratio:{g['ratio']};background:#e7e2d6;overflow:hidden">
              <image-slot id="{g['id']}" role="img" aria-label="{g['alt']}" src="assets/img/{g['src']}.webp" shape="rect" placeholder="" style="position:absolute;inset:0;width:100%;height:100%"></image-slot>
              <span style="position:absolute;top:12px;left:12px;pointer-events:none;padding:5px 9px;background:rgba(16,24,32,0.86);color:#f3f0e8;font-size:12px;font-weight:600;letter-spacing:0.06em">Beispielbild</span>
            </div>
            <figcaption style="display:flex;flex-direction:column;gap:4px;border-top:1px solid rgba(28,30,34,0.14);padding-top:12px">
              <span style="font-size:13px;font-weight:600;letter-spacing:0.1em;text-transform:uppercase;color:#28496f">{g['k']}</span>
              <span style="font-family:'Cormorant Garamond',Palatino,Georgia,serif;font-size:24px;line-height:1.2">{g['t']}</span>
            </figcaption>
          </figure>
        </li>''')
    return '\n        '.join(out)

def faq_html():
    out = []
    for i, (q, a) in enumerate(FAQ):
        out.append(f'''<div style="border-top:1px solid rgba(28,30,34,0.25)">
          <h3 style="margin:0">
            <button type="button" id="faq-b{i}" class="faq-btn" aria-expanded="false" aria-controls="faq-p{i}" style="width:100%;display:flex;justify-content:space-between;align-items:center;gap:24px;padding:22px 0;min-height:64px;background:none;border:0;text-align:left;cursor:pointer;color:#1c1e22;font-family:'Cormorant Garamond',Palatino,Georgia,serif;font-weight:500;font-size:clamp(1.4rem,2vw,1.75rem);line-height:1.2" style-hover="color:#1f3a5f">
              <span>{q}</span>
              <svg aria-hidden="true" width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="1.3" style="flex:none"><path d="M1 9h16"></path><path class="faq-vert" d="M9 1v16" style="transform-origin:9px 9px;transition:transform 280ms cubic-bezier(0.22,1,0.36,1)"></path></svg>
            </button>
          </h3>
          <div id="faq-p{i}" class="faq-panel" role="region" aria-labelledby="faq-b{i}">
            <div class="faq-inner">
              <p style="margin:0;padding:0 48px 26px 0;font-size:17px;line-height:1.6;color:#5c6570;max-width:40em;text-wrap:pretty">{a}</p>
            </div>
          </div>
        </div>''')
    return '\n      '.join(out)

# ───────────────────────── Seitenrahmen ─────────────────────────
def head(title, desc, og=None, intro=False):
    ogt = f'''
<meta property="og:type" content="website">
<meta property="og:title" content="{og[0]}">
<meta property="og:description" content="{og[1]}">
<meta property="og:image" content="assets/img/hero-4x5.webp">''' if og else ''
    intro_js = '''
<script>
/* Intro-Modus vor dem ersten Bild festlegen: full = ganzes Intro (einmal pro Sitzung), short = kurze Einblendung bei
   «Bewegung reduzieren», none = kein Intro. Fallback: nach 12 s gilt das Intro in jedem Fall als beendet. */
(function () {
  var r = document.documentElement, m = 'full';
  try { if (sessionStorage.getItem('aw-intro-seen')) m = 'none'; } catch (e) {}
  if (m === 'full' && window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) m = 'short';
  r.setAttribute('data-intro', m);
  setTimeout(function () { var v = r.getAttribute('data-intro'); if (v === 'full' || v === 'short') r.setAttribute('data-intro', 'done'); }, 12000);
})();
</script>''' if intro else ''
    fonts = ['source-sans-3-latin-400-normal', 'source-sans-3-latin-600-normal', 'cormorant-garamond-latin-500-normal'] + (['cormorant-garamond-latin-500-italic'] if intro else [])
    # Vorladen nur über http(s): beim direkten Öffnen der Datei (file://) blockiert Chrome solche Anfragen.
    preload = ('<script>\ndocument.documentElement.className = \'js\';\nif (location.protocol !== \'file:\') {\n  ['
               + ', '.join(f"'{f}'" for f in fonts)
               + "].forEach(function (f) {\n    var l = document.createElement('link'); l.rel = 'preload'; l.as = 'font'; l.type = 'font/woff2';\n    l.crossOrigin = 'anonymous'; l.href = 'assets/fonts/' + f + '.woff2'; document.head.appendChild(l);\n  });\n}\n</script>")
    return f'''<!DOCTYPE html>
<html lang="de-CH" class="no-js">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="robots" content="noindex, nofollow">
<meta name="theme-color" content="#1f3a5f">{ogt}
<link rel="icon" href="assets/icons/favicon.svg" type="image/svg+xml">
<link rel="icon" href="assets/icons/favicon-32.png" type="image/png" sizes="32x32">
<link rel="apple-touch-icon" href="assets/icons/apple-touch-icon.png">
{preload}
<link rel="stylesheet" href="assets/css/styles.css">{intro_js}
</head>'''

SKIP = '<a href="#inhalt" style="position:fixed;left:16px;top:-80px;z-index:100;background:#f3f0e8;color:#14283f;padding:12px 16px;font-weight:600;transition:top 160ms" style-focus="top:12px">Zum Inhalt</a>'

def build_index():
    tpl = rd(f'{P}/Atelier W.dc.html')
    body = tpl[tpl.index('</helmet>') + len('</helmet>'):tpl.index('</x-dc>')]
    pre, _hdr, rest = cut(body, '<header class="hd"', '</header>')
    mid1, konf, rest = cut(rest, '<section id="konfigurator"', '</section>')
    mid2, anfr, tail = cut(rest, '<section id="anfrage"', '</section>')
    assert pre.strip() == SKIP.replace('style-focus="top:12px"', 'style-focus="top:12px"'), pre
    mid1 = rep(mid1, 'onClick="{{ ctaVerein }}"', 'data-cta="Verein oder Club"')
    mid1 = rep(mid1, 'onClick="{{ ctaFirma }}"', 'data-cta="Unternehmen"')
    mid1 = rep(mid1, 'onClick="{{ ctaPrivat }}"', 'data-cta="Privatperson"')
    mid1 = rep(mid1, '<ol ref="{{ processRef }}"', '<ol id="process"')
    mid1 = rep(mid1, '<span style="position:absolute;inset:0;background:#1f3a5f;transform-origin:left;transform:{{ pline }};', '<span class="pline" style="position:absolute;inset:0;background:#1f3a5f;transform-origin:left;', 5)
    mid2 = rep(mid2, 'onClick="{{ toColors }}"', 'data-js="to-colors"')
    mid2 = replace_block(mid2, '<sc-for list="{{ gallery }}"', 'sc-for', gallery_html())
    mid2 = replace_block(mid2, '<sc-for list="{{ faqs }}"', 'sc-for', faq_html())
    tail = rep(tail, '© {{ year }} Atelier W', '© <span data-year>2026</span> Atelier W')
    page = (SKIP + '\n\n' + header_html() + mid1 + konf_html(konf) + mid2 + anfrage_html(anfr) + tail)
    page = tx_generic(page)
    intro = '<div id="aw-intro"><div class="intro-bg" aria-hidden="true"></div></div>\n'
    doc = (head('Atelier W – Personalisierte Uhren für besondere Anlässe',
                'Personalisierte Uhren für Vereine, Unternehmen und private Meilensteine. Gestaltung erkunden, Uhr konfigurieren und eine persönliche Anfrage vorbereiten.',
                og=('Atelier W – Personalisierte Uhren für besondere Anlässe', 'Website-Demonstration: personalisierte Uhren für Vereine, Unternehmen und private Anlässe. Kein Shop.'),
                intro=True)
           + '\n<body>\n' + intro + page.strip() + '\n<script src="assets/js/intro.js" defer></script>\n<script src="assets/js/app.js" defer></script>\n</body>\n</html>\n')
    return doc

def build_sub(fname, title_desc):
    tpl = rd(f'{P}/{fname}')
    body = tpl[tpl.index('</helmet>') + len('</helmet>'):tpl.index('</x-dc>')]
    body = rep(body, '© {{ year }} Atelier W', '© <span data-year>2026</span> Atelier W')
    body = tx_generic(body)
    return head(*title_desc) + '\n<body>\n' + body.strip() + '\n<script src="assets/js/app.js" defer></script>\n</body>\n</html>\n'

def css_generated():
    out = ['/* ── Hover (nur Geräte mit Maus/Trackpad) und Touch-Ersatz (:active) – automatisch erzeugt ── */']
    hov, act, base = [], [], []
    for css, (n, back) in sorted(HOVER.items(), key=lambda x: x[1][0]):
        decls = [d.strip() for d in css.split(';') if d.strip()]
        shift = None
        keep = []
        for d in decls:
            k, v = [x.strip() for x in d.split(':', 1)]
            if k == 'gap': shift = True
            else: keep.append(f'{k}:{v}!important')
        sel = f'[data-hv="{n}"]'
        if keep:
            hov.append(f'{sel}:hover{{{";".join(keep)}}}')
            act.append(f'{sel}:active{{{";".join(keep)}}}')
        if shift:
            dx = '-4px' if back else '4px'
            base.append(f'{sel} svg{{transition:transform 220ms cubic-bezier(0.22,1,0.36,1)}}')
            hov.append(f'{sel}:hover svg{{transform:translateX({dx})}}')
            act.append(f'{sel}:active svg{{transform:translateX({dx})}}')
    out += base
    out.append('@media (hover: hover) and (pointer: fine) {\n  ' + '\n  '.join(hov) + '\n}')
    out.append('@media (hover: none), (pointer: coarse) {\n  ' + '\n  '.join(act) + '\n}')
    for css, n in FOCUS.items():
        decls = ';'.join(f'{d.strip()}!important' for d in css.split(';') if d.strip())
        out.append(f'[data-fc="{n}"]:focus{{{decls}}}')
    return '\n'.join(out) + '\n'

def main():
    os.makedirs(OUT, exist_ok=True)
    for d in ['assets/css', 'assets/js', 'assets/fonts', 'assets/img', 'assets/logo', 'assets/icons']:
        os.makedirs(f'{OUT}/{d}', exist_ok=True)
    idx = build_index()
    imp = build_sub('Impressum.dc.html', ('Impressum – Atelier W', 'Impressum der Website-Demonstration von Atelier W. Nicht bestätigte Angaben sind als Platzhalter gekennzeichnet.'))
    dat = build_sub('Datenschutz.dc.html', ('Datenschutz – Atelier W', 'Datenschutzerklärung der Website-Demonstration von Atelier W. Angaben zu verantwortlicher Stelle und Hosting sind Platzhalter.'))
    # Datenschutztext an lokale Schriften anpassen
    dat = rep(dat, 'Bilder werden von derselben Website geladen. Die Schriften Cormorant Garamond und Source Sans 3 werden in dieser Demonstration über Google Fonts (fonts.googleapis.com, fonts.gstatic.com) eingebunden; dabei übermittelt der Browser technische Verbindungsdaten wie die IP-Adresse an Google. Für einen Livebetrieb ist vorgesehen, die Schriften lokal von derselben Website auszuliefern.',
              'Schriften und Bilder werden von derselben Website geladen. Es werden keine externen Schriftdienste oder Content-Delivery-Netzwerke verwendet.')
    for name, doc in [('index.html', idx), ('impressum.html', imp), ('datenschutz.html', dat)]:
        assert 'ß' not in re.sub(r'<[^>]+>', '', doc), name
        assert 'https://' not in doc and 'http://' not in doc.replace('http://www.w3.org', ''), name
        open(f'{OUT}/{name}', 'w', encoding='utf-8').write(doc)
    css = rd(f'{S}/src/base.css') + '\n' + rd(f'{S}/../header/header.css') + '\n' + WATCH.css() + '\n' + css_generated()
    open(f'{OUT}/assets/css/styles.css', 'w', encoding='utf-8').write(css)
    for f in ['intro.js', 'app.js']:
        shutil.copy(f'{S}/src/{f}', f'{OUT}/assets/js/{f}')
    # Bilder, Logos, Schriften
    for f in os.listdir(f'{P}/assets/img'):
        shutil.copy(f'{P}/assets/img/{f}', f'{OUT}/assets/img/{f}')
    for f in os.listdir(f'{P}/uploads/AtelierW-Bilder'):
        if f.endswith('-720.webp'):
            shutil.copy(f'{P}/uploads/AtelierW-Bilder/{f}', f'{OUT}/assets/img/{f}')
    for f in ['atelier-w-logo.svg', 'atelier-w-logo-white.svg']:
        shutil.copy(f'{P}/assets/logo/{f}', f'{OUT}/assets/logo/{f}')
    for pkg, files, lic in [('cormorant-garamond', ['latin-500-normal', 'latin-600-normal', 'latin-500-italic'], 'OFL-Cormorant-Garamond.txt'),
                            ('source-sans-3', ['latin-400-normal', 'latin-500-normal', 'latin-600-normal'], 'OFL-Source-Sans-3.txt')]:
        root = [d for d in os.listdir(FONTS) if d.startswith(f'fontsource-{pkg}-') and os.path.isdir(f'{FONTS}/{d}')][0]
        for f in files:
            shutil.copy(f'{FONTS}/{root}/package/files/{pkg}-{f}.woff2', f'{OUT}/assets/fonts/{pkg}-{f}.woff2')
        shutil.copy(f'{FONTS}/{root}/package/LICENSE', f'{OUT}/assets/fonts/{lic}')
    for f in ['favicon.svg', 'favicon-32.png', 'apple-touch-icon.png']:
        shutil.copy(f'{S}/icons/{f}', f'{OUT}/assets/icons/{f}')
    shutil.copy(f'{S}/src/README.md', f'{OUT}/README.md')
    open(f'{OUT}/.nojekyll', 'w').close()
    print('hover rules:', len(HOVER), 'focus rules:', len(FOCUS))

main()
