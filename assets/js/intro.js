/* Atelier AW – Intro
 *
 * Ablauf (volle Version, ca. 7,2 s): Die Komponenten einer Uhr schweben einzeln ein (Armband, Werk mit Rotor,
 * Gehäuse, Krone, Zifferblatt, Zeiger) und stehen kurz als Explosionsdarstellung im Raum → sie fügen sich Schritt
 * für Schritt zur fertigen Uhr zusammen → Zeiger laufen auf 10:10, «Jede Uhr ein Unikat.» → Logo fliegt in den
 * Header, das Intro blendet weich in die Startseite über.
 *
 * Wann welche Version läuft, entscheidet ein kleines Skript im <head> von index.html:
 *   full  = erster Besuch in dieser Browser-Sitzung (sessionStorage «aw-intro-seen»)
 *   short = Systemeinstellung «Bewegung reduzieren»: nur kurze Einblendung (SHORT)
 *   none  = Intro wurde in dieser Sitzung schon gezeigt
 *
 * ZEITEN ANPASSEN: alle Angaben in Sekunden ab Start in der Tabelle T unten.
 * Jede Phase ist [Beginn, Ende]; Lücken zwischen den Phasen sind die ruhigen «Stehmomente».
 * Die Gesamtdauer ergibt sich aus T.out[1].
 */
(function () {
  'use strict';

  var T = {
    stageIn:  [0.00, 0.60], // Bühne blendet ein
    arrive:   [0.15, 2.10], // Komponenten schweben nacheinander ein (gestaffelt, siehe PARTS.a)
    guide:    [0.60, 1.60], // feine Montagelinie zeichnet sich
    assemble: [2.30, 4.60], // Komponenten fügen sich zusammen (gestaffelt, siehe PARTS.m)
    glass:    [4.45, 5.15], // Lichtreflex über das Saphirglas
    hands:    [4.55, 5.45], // Zeiger laufen auf 10:10
    tagline:  [5.05, 5.65], // «Jede Uhr ein Unikat.»
    progress: [0.20, 5.60], // Fortschrittslinie unten
    out:      [5.95, 7.15]  // Übergang: Logo fliegt in den Header, Intro blendet aus (Crossfade)
  };
  var SHORT = { logoIn: [0.00, 0.30], fadeOut: [0.45, 0.95] }; // kurze Einblendung bei «Bewegung reduzieren»
  var TAGLINE = 'Jede Uhr ein Unikat.';
  var LABELS = [[0, 'Komponenten'], [2.25, 'Montage'], [4.70, 'Fertig']];
  /* Komponenten: x/y = Lage in der Explosionsdarstellung (relativ zur Endlage, Einheiten der 400er-Skizze),
     r = Drehung beim Einschweben, a = Ankunft [Beginn, Ende], m = Montage [Beginn, Ende] */
  var PARTS = {
    strapTop: { x: 0, y: -70, r: 0, a: [0.15, 0.95], m: [3.85, 4.55] },
    strapBot: { x: 0, y: 70, r: 0, a: [0.25, 1.05], m: [3.85, 4.55] },
    movement: { x: -128, y: 112, r: -18, a: [0.35, 1.25], m: [2.30, 3.15] },
    kase:     { x: 0, y: 0, r: 0, a: [0.55, 1.45], m: [2.30, 2.30] },
    crown:    { x: 84, y: 0, r: 0, a: [0.75, 1.55], m: [2.85, 3.45] },
    dial:     { x: 122, y: -104, r: 14, a: [0.95, 1.75], m: [3.10, 3.95] },
    hands:    { x: 196, y: -170, r: 24, a: [1.20, 2.10], m: [3.55, 4.30] }
  };
  var d = document, root = d.documentElement, ov = d.getElementById('aw-intro');
  var mode = root.getAttribute('data-intro');
  if (!ov) return;
  if (mode !== 'full' && mode !== 'short') { ov.parentNode.removeChild(ov); return; }
  try { sessionStorage.setItem('aw-intro-seen', '1'); } catch (e) {}

  var NS = 'http://www.w3.org/2000/svg';
  var C = { ink: '#101820', navy: '#14283f', ivory: '#f3f0e8', ice: '#c5d4e4', dim: 'rgba(197,212,228,0.22)' };
  var LOGO = 'assets/logo/atelier-w-logo-white.svg';
  var bg = ov.querySelector('.intro-bg');

  function el(tag, css, parent) { var e = d.createElement(tag); if (css) e.style.cssText = css; if (parent) parent.appendChild(e); return e; }
  function sv(tag, attrs, parent) { var e = d.createElementNS(NS, tag); for (var k in attrs) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; }
  function clamp(x) { return Math.max(0, Math.min(1, x)); }
  function seg(t, r) { return clamp((t - r[0]) / (r[1] - r[0])); }
  function eo(x) { return 1 - Math.pow(1 - x, 3); }                                       // ease-out
  function eio(x) { return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; }   // ease-in-out
  function lerp(a, b, k) { return a + (b - a) * k; }

  var done = false;
  function unlock() { root.setAttribute('data-intro', 'done'); }
  function finish() {
    if (done) return; done = true;
    d.removeEventListener('keydown', onKey);
    unlock();
    if (ov.parentNode) ov.parentNode.removeChild(ov);
    if (flyer && flyer.parentNode) flyer.parentNode.removeChild(flyer);
    window.dispatchEvent(new Event('aw-intro-done'));
  }
  function onKey(e) {
    if (done) return;
    if (e.key === 'Escape') skipNow();
    else if (e.key === 'Tab' && skip) { e.preventDefault(); skip.focus(); }
  }
  d.addEventListener('keydown', onKey);
  var flyer = null, skip = null;

  /* ───────────── kurze Einblendung (prefers-reduced-motion) ───────────── */
  if (mode === 'short') {
    var mark = el('img', 'position:relative;width:min(30vmin,180px);height:auto;opacity:0', ov);
    mark.src = LOGO; mark.alt = ''; mark.setAttribute('aria-hidden', 'true');
    var s0 = null;
    var tick = function (now) {
      if (s0 === null) s0 = now;
      var t = (now - s0) / 1000;
      mark.style.opacity = seg(t, SHORT.logoIn) * (1 - seg(t, SHORT.fadeOut));
      ov.style.opacity = 1 - seg(t, SHORT.fadeOut);
      if (t >= SHORT.fadeOut[1]) return finish();
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
    return;
  }

  /* ───────────── volle Version ───────────── */
  var canBlur = window.matchMedia && window.matchMedia('(hover: hover) and (pointer: fine)').matches; // Unschärfe nur am Desktop

  var stage = el('div', 'position:relative;width:min(50vmin,400px);aspect-ratio:1/1;margin-bottom:8vh;opacity:0;will-change:transform,opacity', ov);
  stage.setAttribute('aria-hidden', 'true');
  var svg = sv('svg', { viewBox: '0 0 400 400', width: '100%', height: '100%', style: 'display:block;overflow:visible' }, stage);
  var defs = sv('defs', {}, svg);
  function grad(id, type, attrs, stops) { var g = sv(type, Object.assign({ id: id }, attrs), defs); stops.forEach(function (st) { sv('stop', { offset: st[0], 'stop-color': st[1], 'stop-opacity': st[2] == null ? 1 : st[2] }, g); }); return g; }
  grad('awSteel', 'linearGradient', { x1: 0, y1: 0, x2: 1, y2: 1 }, [['0', '#f4f6f8'], ['0.3', '#a9b4bf'], ['0.55', '#e8edf1'], ['0.8', '#7d8a97'], ['1', '#c3ccd5']]);
  grad('awSteel2', 'linearGradient', { x1: 1, y1: 0, x2: 0, y2: 1 }, [['0', '#7d8a97'], ['0.4', '#f4f6f8'], ['1', '#a9b4bf']]);
  grad('awSun', 'radialGradient', { cx: '50%', cy: '42%', r: '65%' }, [['0', '#3a6a9a'], ['0.6', '#1f3a5f'], ['1', '#101c2c']]);
  grad('awMvt', 'radialGradient', { cx: '45%', cy: '40%', r: '70%' }, [['0', '#c3ccd5'], ['1', '#5d6a77']]);
  grad('awRotor', 'linearGradient', { x1: 0, y1: 0, x2: 1, y2: 1 }, [['0', '#e3c78c'], ['0.5', '#c9a35a'], ['1', '#8a6a32']]);
  grad('awStrap', 'linearGradient', { x1: 0, y1: 0, x2: 1, y2: 0 }, [['0', '#0d1622'], ['0.5', '#1f3a5f'], ['1', '#0d1622']]);
  grad('awFadeT', 'linearGradient', { x1: 0, y1: 0, x2: 0, y2: 1 }, [['0', '#101820', 1], ['0.75', '#101820', 0]]);
  grad('awFadeB', 'linearGradient', { x1: 0, y1: 1, x2: 0, y2: 0 }, [['0', '#101820', 1], ['0.75', '#101820', 0]]);
  grad('awGlass', 'linearGradient', { x1: 0, y1: 0, x2: 1, y2: 0 }, [['0', '#ffffff', 0], ['0.5', '#ffffff', 0.32], ['1', '#ffffff', 0]]);
  var cl = sv('clipPath', { id: 'awDialClip' }, defs); sv('circle', { cx: 200, cy: 200, r: 101 }, cl);

  var CX = 200, CY = 200;
  function pol(r, deg) { var a = (deg - 90) * Math.PI / 180; return [CX + r * Math.cos(a), CY + r * Math.sin(a)]; }
  function grp() { return sv('g', { opacity: 0 }, svg); }

  // Montagelinie (Explosionsachse)
  var guide = sv('line', { x1: CX - 150, y1: CY + 132, x2: CX + 214, y2: CY - 190, stroke: C.ice, 'stroke-width': 0.8, 'stroke-dasharray': '3 6', opacity: 0 }, svg);

  // Armband oben und unten
  var G = {};
  G.strapTop = grp();
  sv('path', { d: 'M152 24 L248 24 L244 92 L156 92 Z', fill: 'url(#awStrap)', stroke: 'rgba(197,212,228,0.35)', 'stroke-width': 0.8 }, G.strapTop);
  sv('rect', { x: 150, y: 20, width: 100, height: 46, fill: 'url(#awFadeT)' }, G.strapTop);
  G.strapBot = grp();
  sv('path', { d: 'M156 308 L244 308 L248 376 L152 376 Z', fill: 'url(#awStrap)', stroke: 'rgba(197,212,228,0.35)', 'stroke-width': 0.8 }, G.strapBot);
  sv('rect', { x: 150, y: 334, width: 100, height: 46, fill: 'url(#awFadeB)' }, G.strapBot);
  [326, 344].forEach(function (y) { sv('ellipse', { cx: 200, cy: y, rx: 2.6, ry: 3.6, fill: 'rgba(0,0,0,0.5)' }, G.strapBot); });

  // Werk mit Rotor
  G.movement = grp();
  sv('circle', { cx: CX, cy: CY, r: 98, fill: 'url(#awMvt)', stroke: '#4e5965', 'stroke-width': 1 }, G.movement);
  for (var k = 0; k < 24; k++) { var p1 = pol(30, k * 15), p2 = pol(94, k * 15); sv('line', { x1: p1[0], y1: p1[1], x2: p2[0], y2: p2[1], stroke: 'rgba(255,255,255,0.12)', 'stroke-width': 3 }, G.movement); }
  [[-0.5, 0.42], [0.46, 0.5], [0.18, -0.58], [-0.36, -0.46]].forEach(function (j) { sv('circle', { cx: CX + j[0] * 98, cy: CY + j[1] * 98, r: 3.2, fill: '#a3122b', stroke: '#e8c7cc', 'stroke-width': 1 }, G.movement); });
  sv('circle', { cx: CX - 42, cy: CY + 34, r: 22, fill: 'none', stroke: '#c9a35a', 'stroke-width': 2.2 }, G.movement);
  var rotor = sv('g', {}, G.movement);
  sv('path', { d: 'M' + (CX - 90) + ' ' + CY + ' A90 90 0 0 1 ' + (CX + 90) + ' ' + CY + ' L' + (CX + 14) + ' ' + CY + ' A14 14 0 0 0 ' + (CX - 14) + ' ' + CY + 'Z', fill: 'url(#awRotor)', stroke: 'rgba(0,0,0,0.35)', 'stroke-width': 0.8 }, rotor);
  for (k = 1; k < 12; k++) { var q1 = pol(18, -90 + k * 15), q2 = pol(80, -90 + k * 15); sv('line', { x1: q1[0], y1: q1[1], x2: q2[0], y2: q2[1], stroke: 'rgba(0,0,0,0.22)', 'stroke-width': 1 }, rotor); }
  sv('circle', { cx: CX, cy: CY, r: 11, fill: 'url(#awSteel)', stroke: 'rgba(0,0,0,0.45)', 'stroke-width': 0.8 }, G.movement);

  // Gehäuse (Ring mit Hörnern)
  G.kase = grp();
  [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(function (q) {
    var lx = CX + q[0] * 66, y0 = CY + q[1] * 92, y1 = CY + q[1] * 118;
    sv('path', { d: 'M' + (lx - 16) + ' ' + y0 + ' L' + (lx - 13) + ' ' + y1 + ' Q' + lx + ' ' + (y1 + q[1] * 8) + ' ' + (lx + 13) + ' ' + y1 + ' L' + (lx + 16) + ' ' + y0 + 'Z', fill: 'url(#awSteel)', stroke: 'rgba(0,0,0,0.3)', 'stroke-width': 0.8 }, G.kase);
  });
  sv('path', { d: 'M' + CX + ' ' + (CY - 124) + ' a124 124 0 1 0 0.01 0Z M' + CX + ' ' + (CY - 103) + ' a103 103 0 1 1 -0.01 0Z', 'fill-rule': 'evenodd', fill: 'url(#awSteel)', stroke: 'rgba(0,0,0,0.35)', 'stroke-width': 1 }, G.kase);
  sv('circle', { cx: CX, cy: CY, r: 113, fill: 'none', stroke: 'url(#awSteel2)', 'stroke-width': 13, opacity: 0.85 }, G.kase);
  sv('circle', { cx: CX, cy: CY, r: 122, fill: 'none', stroke: 'rgba(255,255,255,0.55)', 'stroke-width': 1 }, G.kase);

  // Krone
  G.crown = grp();
  sv('rect', { x: CX + 121, y: CY - 14, width: 18, height: 28, rx: 4, fill: 'url(#awSteel)', stroke: 'rgba(0,0,0,0.35)', 'stroke-width': 0.8 }, G.crown);
  [125, 129, 133].forEach(function (x) { sv('line', { x1: CX + x, y1: CY - 12, x2: CX + x, y2: CY + 12, stroke: 'rgba(0,0,0,0.3)', 'stroke-width': 0.8 }, G.crown); });

  // Zifferblatt
  G.dial = grp();
  sv('circle', { cx: CX, cy: CY, r: 102, fill: 'url(#awSun)' }, G.dial);
  for (k = 0; k < 90; k++) { var s1 = pol(102, k * 4); sv('line', { x1: CX, y1: CY, x2: s1[0], y2: s1[1], stroke: 'rgba(255,255,255,0.045)', 'stroke-width': 1 }, G.dial); }
  for (k = 0; k < 60; k++) {
    var hr = k % 5 === 0, i1 = pol(hr ? 76 : 90, k * 6), i2 = pol(96, k * 6);
    sv('line', { x1: i1[0], y1: i1[1], x2: i2[0], y2: i2[1], stroke: C.ivory, 'stroke-width': hr ? (k === 0 ? 4.4 : 3) : 0.8, opacity: hr ? 0.95 : 0.5 }, G.dial);
  }
  sv('circle', { cx: CX, cy: CY, r: 102, fill: 'none', stroke: 'rgba(255,255,255,0.18)', 'stroke-width': 1 }, G.dial);

  // Zeiger
  G.hands = grp();
  var hH = sv('line', { x1: CX, y1: CY + 10, x2: CX, y2: CY - 52, stroke: C.ivory, 'stroke-width': 4.6, 'stroke-linecap': 'round' }, G.hands);
  var hM = sv('line', { x1: CX, y1: CY + 14, x2: CX, y2: CY - 84, stroke: C.ivory, 'stroke-width': 2.6, 'stroke-linecap': 'round' }, G.hands);
  sv('circle', { cx: CX, cy: CY, r: 5, fill: C.ivory }, G.hands);

  // Glasreflex (Saphirglas)
  var glass = sv('g', { 'clip-path': 'url(#awDialClip)', opacity: 0 }, svg);
  var shine = sv('rect', { x: -60, y: 60, width: 70, height: 300, fill: 'url(#awGlass)', transform: 'rotate(24 200 200)' }, glass);

  // Logo auf dem Zifferblatt (HTML, damit es später in den Header fliegen kann)
  var logo = el('img', 'position:absolute;left:50%;top:63%;width:19%;height:auto;transform:translate(-50%,-50%);opacity:0;will-change:transform,opacity', stage);
  logo.src = LOGO; logo.alt = '';

  var tag = el('div', 'position:absolute;left:0;right:0;top:calc(100% + 22px);text-align:center;font-family:"Cormorant Garamond",Georgia,serif;font-style:italic;font-weight:500;font-size:clamp(19px,2.6vmin,26px);color:' + C.ice + ';opacity:0', stage);
  tag.textContent = TAGLINE;

  // Fortschritt
  var bar = el('div', 'position:absolute;left:50%;bottom:clamp(36px,8vh,72px);width:min(360px,64vw);transform:translateX(-50%);display:flex;flex-direction:column;gap:12px;opacity:0', ov);
  bar.setAttribute('aria-hidden', 'true');
  var meta = el('div', 'display:flex;justify-content:space-between;font-size:11px;font-weight:600;letter-spacing:0.16em;text-transform:uppercase;color:' + C.ice, bar);
  var metaL = el('span', '', meta);
  var pct = el('span', 'font-variant-numeric:tabular-nums', meta);
  var track = el('div', 'position:relative;height:1px;background:' + C.dim, bar);
  var fill = el('div', 'position:absolute;inset:0;background:' + C.ivory + ';transform-origin:left;transform:scaleX(0)', track);
  var dot = el('div', 'position:absolute;top:-2px;left:-2.5px;width:5px;height:5px;border-radius:50%;background:' + C.ivory + ';box-shadow:0 0 10px 2px rgba(197,212,228,0.7);will-change:transform', track);

  skip = el('button', 'position:absolute;top:calc(clamp(16px,3vh,28px) + env(safe-area-inset-top));right:clamp(16px,3vw,32px);min-height:44px;padding:0 14px;background:none;border:1px solid ' + C.dim + ';color:' + C.ice + ';font:600 12px "Source Sans 3",sans-serif;letter-spacing:0.14em;text-transform:uppercase;cursor:pointer;border-radius:2px;opacity:0;transition:color 200ms,border-color 200ms', ov);
  skip.type = 'button'; skip.id = 'aw-intro-skip'; skip.textContent = 'Überspringen';
  skip.setAttribute('aria-label', 'Intro überspringen');

  flyer = el('img', 'position:fixed;left:0;top:0;z-index:2147483001;pointer-events:none;opacity:0;transform-origin:0 0;will-change:transform');
  flyer.src = LOGO; flyer.alt = ''; flyer.setAttribute('aria-hidden', 'true');
  d.body.appendChild(flyer);

  var t = 0, last = null, fly = null, trackW = 0;
  function skipNow() { if (t < T.out[0]) t = T.out[0]; }
  skip.addEventListener('click', skipNow);
  ov.addEventListener('touchmove', function (e) { e.preventDefault(); }, { passive: false });

  function labelAt(time) {
    var idx = 0;
    for (var j = 0; j < LABELS.length; j++) if (time >= LABELS[j][0]) idx = j;
    var start = LABELS[idx][0], next = idx + 1 < LABELS.length ? LABELS[idx + 1][0] : Infinity;
    var op = Math.min(idx === 0 ? 1 : eo(seg(time, [start, start + 0.35])), 1 - seg(time, [next - 0.2, next]));
    return { text: LABELS[idx][1], op: op };
  }
  // Lage einer Komponente: kommt aus 1,7-facher Entfernung, steht in der Explosionslage, fährt in die Endlage
  function place(name, time) {
    var P = PARTS[name], ka = eo(seg(time, P.a)), km = P.m[1] > P.m[0] ? eio(seg(time, P.m)) : (time >= P.m[0] ? 1 : 0);
    var f = (1 - km) * (1 + (1 - ka) * 0.7);
    var drift = (1 - km) * Math.sin(time * 1.6 + P.x * 0.01) * 2.2; // ruhiges Schweben
    return { x: P.x * f, y: P.y * f + drift, r: P.r * (1 - ka) * (1 - km), o: ka, k: km };
  }

  function frame(now) {
    if (done) return;
    if (last !== null) t += Math.min(0.1, (now - last) / 1000);
    last = now;
    if (!trackW) trackW = track.getBoundingClientRect().width;

    var si = eo(seg(t, T.stageIn)), ui = eo(seg(t, [0.3, 1.0]));
    for (var n in G) {
      var pl = place(n, t);
      G[n].setAttribute('opacity', pl.o.toFixed(3));
      G[n].setAttribute('transform', 'translate(' + pl.x.toFixed(2) + ' ' + pl.y.toFixed(2) + ') rotate(' + pl.r.toFixed(2) + ' 200 200)');
    }
    rotor.setAttribute('transform', 'rotate(' + (t * 70 * (1 - eio(seg(t, PARTS.movement.m))) - 30) + ' 200 200)');
    var gd = eio(seg(t, T.guide)), ga = eio(seg(t, [T.assemble[0], T.assemble[0] + 0.9]));
    guide.setAttribute('opacity', (0.45 * gd * (1 - ga)).toFixed(3));
    guide.setAttribute('x2', (CX - 150 + 364 * gd).toFixed(1)); guide.setAttribute('y2', (CY + 132 - 322 * gd).toFixed(1));

    // Logo sitzt auf dem Zifferblatt und kommt mit ihm
    var dp = place('dial', t), scl = stage.offsetWidth / 400;
    logo.style.opacity = Math.min(dp.o, eo(seg(t, [PARTS.dial.m[1] - 0.3, PARTS.dial.m[1] + 0.3]))) * (fly ? 0 : 1);
    logo.style.transform = 'translate(calc(-50% + ' + (dp.x * scl).toFixed(1) + 'px), calc(-50% + ' + (dp.y * scl).toFixed(1) + 'px))';

    // Glas und Zeiger
    var gp = seg(t, T.glass);
    glass.setAttribute('opacity', (Math.sin(gp * Math.PI) * 0.9).toFixed(3));
    shine.setAttribute('x', (-60 + gp * 380).toFixed(1));
    var hp = eio(seg(t, T.hands));
    hM.setAttribute('transform', 'rotate(' + lerp(-120, 60, hp) + ' 200 200)');
    hH.setAttribute('transform', 'rotate(' + lerp(240, 305, hp) + ' 200 200)');

    var tg = eo(seg(t, T.tagline));
    tag.style.opacity = tg * (1 - eo(seg(t, [T.out[0], T.out[0] + 0.4])));
    tag.style.transform = 'translateY(' + ((1 - tg) * 8) + 'px)';

    var p = seg(t, T.progress), pe = p < 1 ? p * (2 - p) * 0.5 + p * 0.5 : 1;
    fill.style.transform = 'scaleX(' + pe + ')';
    dot.style.transform = 'translateX(' + (pe * trackW) + 'px)';
    pct.textContent = String(Math.round(pe * 100)).padStart(3, '0') + ' %';
    var lb = labelAt(t);
    if (metaL.textContent !== lb.text) metaL.textContent = lb.text;
    metaL.style.opacity = lb.op;

    // Ausgang: Logo fliegt an die Header-Position, Intro blendet über (Crossfade)
    var op = seg(t, T.out);
    var outFade = 1 - eo(seg(t, [T.out[0], T.out[0] + 0.35]));
    if (op > 0) {
      if (!fly) {
        logo.style.opacity = 1; logo.style.transform = 'translate(-50%,-50%)';
        var ra2 = logo.getBoundingClientRect();
        var hdr = d.querySelector('header .brand img');
        var rb = hdr ? hdr.getBoundingClientRect() : { left: 24, top: 14, width: ra2.width * 0.5, height: ra2.height * 0.5 };
        fly = { a: ra2, b: rb };
        flyer.style.width = ra2.width + 'px'; flyer.style.height = ra2.height + 'px';
        flyer.style.transform = 'translate(' + ra2.left + 'px,' + ra2.top + 'px)';
        flyer.style.opacity = 1; logo.style.opacity = 0;
      }
      var k2 = eio(op), A = fly.a, B = fly.b;
      var sc = lerp(1, B.height / A.height, k2);
      flyer.style.transform = 'translate(' + lerp(A.left, B.left, k2) + 'px,' + lerp(A.top, B.top, k2) + 'px) scale(' + sc + ')';
      var so = eo(seg(t, [T.out[0], T.out[0] + 0.65]));
      stage.style.transform = 'scale(' + (1 + eo(op) * 0.1) + ')';
      stage.style.opacity = 1 - so;
      if (canBlur) stage.style.filter = 'blur(' + (so * 6) + 'px)';
      bg.style.opacity = 1 - eio(seg(t, [T.out[0] + 0.1, T.out[1] - 0.05]));
    } else {
      stage.style.transform = 'scale(' + (0.97 + si * 0.03) + ')';
      stage.style.opacity = si;
    }
    bar.style.opacity = ui * outFade;
    skip.style.opacity = ui * outFade;
    skip.style.visibility = outFade > 0.02 ? 'visible' : 'hidden';

    if (t >= T.out[1]) return finish();
    requestAnimationFrame(frame);
  }

  function start() { requestAnimationFrame(frame); }
  var fontsReady = d.fonts && d.fonts.load
    ? Promise.all([d.fonts.load('italic 500 24px "Cormorant Garamond"'), d.fonts.load('600 11px "Source Sans 3"')])
    : Promise.resolve();
  Promise.race([fontsReady, new Promise(function (res) { setTimeout(res, 900); })]).then(start, start);
})();
