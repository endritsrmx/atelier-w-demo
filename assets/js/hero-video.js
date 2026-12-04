/* Startseite, Hero: ruhiger Bildwechsel aus echten Fotos und einem kurzen Video.
 * WEITERE BILDER: einfach einen Eintrag in SLIDES ergänzen (Datei unter assets/img/echt/, Name ohne Endung,
 * je eine Version name.webp mit 1440 px und name-720.webp, quadratisch). Videos: mp4 + Poster, siehe Eintrag «video».
 * Offen (fehlen noch als Foto): «Rotor mit Atelier-AW-Gravur», «Skelettwerk Gold».
 * Verhalten: Überblendung 1,4 s, Standzeit 5,5 s, leichter Zoom. «Bewegung reduzieren»: nur erstes Bild.
 * Tab im Hintergrund oder Knopf «Bildwechsel anhalten»: Wechsel pausiert. Mobil werden nur 720-px-Versionen geladen.
 */
(function () {
  'use strict';
  var SLIDES = [
    { img: 'hero-tourbillon-1x1' },   // Tourbillon, grün (erstes Bild = LCP, steht schon im HTML)
    { img: 'hero-aw-sport-1x1' },     // AW-Sport, Schwarz mit rotem Zifferblatt
    { img: 'hero-oktagon-blau-1x1' }, // Oktagon blau
    { img: 'hero-rotor-1x1' },        // Gehäuseboden mit Glas und Rotor
    { video: 'assets/video/hero-fraesen-1x1', poster: 'assets/video/hero-fraesen-poster' } // Fräsen im Atelier, ohne Ton
  ];
  var HOLD = 5500, FADE = 1400;

  var box = document.getElementById('aw-hero-slides'); if (!box) return;
  var btn = document.getElementById('aw-hero-pause');
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var mobile = window.matchMedia('(max-width: 760px)').matches;
  var els = [box.querySelector('.aw-slide')], cur = 0, timer = null, paused = false;

  function build(i) {
    var sd = SLIDES[i], el = document.createElement('div'); el.className = 'aw-slide'; el.setAttribute('data-slide', i);
    if (sd.img) {
      var im = new Image(); im.alt = ''; im.decoding = 'async'; im.width = 1440; im.height = 1440;
      im.src = 'assets/img/echt/' + sd.img + (mobile ? '-720' : '') + '.webp';
      el.appendChild(im);
    } else {
      var v = document.createElement('video'); v.muted = true; v.defaultMuted = true; v.loop = true; v.playsInline = true;
      v.setAttribute('muted', ''); v.setAttribute('playsinline', ''); v.preload = 'auto';
      v.poster = sd.poster + (mobile ? '-720' : '') + '.webp';
      v.src = sd.video + (mobile ? '-720' : '') + '.mp4';
      el.appendChild(v);
    }
    box.appendChild(el); return el;
  }
  function ensure(i) { return els[i] || (els[i] = build(i)); }
  function show(i) {
    var prev = els[cur], next = ensure(i);
    // neu gebaute Folie erst im nächsten Bild einblenden, damit die Überblendung greift
    requestAnimationFrame(function () { requestAnimationFrame(function () {
      next.classList.add('is-on');
      var v = next.querySelector('video'); if (v) { try { v.currentTime = 0; } catch (e) {} var p = v.play(); if (p && p.catch) p.catch(function () {}); }
      if (prev && prev !== next) {
        prev.classList.remove('is-on');
        var pv = prev.querySelector('video'); if (pv) setTimeout(function () { pv.pause(); }, FADE);
      }
    }); });
    cur = i;
    ensure((i + 1) % SLIDES.length); // nächstes Bild vorladen
  }
  function tick() { timer = setTimeout(function () { if (!paused && !document.hidden) show((cur + 1) % SLIDES.length); tick(); }, HOLD + FADE); }
  function setPaused(on) {
    paused = on;
    if (btn) { btn.setAttribute('aria-pressed', String(on)); btn.querySelector('span').textContent = on ? 'Bildwechsel fortsetzen' : 'Bildwechsel anhalten'; }
    var v = els[cur] && els[cur].querySelector('video'); if (v) { if (on) v.pause(); else v.play().catch(function () {}); }
  }
  if (btn) { btn.hidden = false; btn.addEventListener('click', function () { setPaused(!paused); }); }
  document.addEventListener('visibilitychange', function () {
    var v = els[cur] && els[cur].querySelector('video'); if (!v) return;
    if (document.hidden) v.pause(); else if (!paused) v.play().catch(function () {});
  });
  // erst nach dem Intro bzw. nach dem Laden starten
  var started = false;
  function start() { if (started) return; started = true; setTimeout(function () { ensure(1); tick(); }, 600); }
  if (document.documentElement.getAttribute('data-intro') === 'full') { window.addEventListener('aw-intro-done', start, { once: true }); setTimeout(start, 13000); }
  else if (document.readyState === 'complete') start(); else window.addEventListener('load', start, { once: true });
})();
