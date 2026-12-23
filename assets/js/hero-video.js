/* Startseite, Hero: Tourbillon-Video als Loop (14 s, ohne Ton). Das Standbild steht im HTML und ist Bild 0 des Videos.
 * Dateien: assets/video/hero-tourbillon.webm/.mp4 (1920×1080), mobil hero-tourbillon-720.mp4 (720×720).
 * Quelle: Remotion-Projekt «watch-hero» (Komposition WatchHero).
 * Verhalten: lädt erst nach Intro bzw. Seitenaufbau. «Bewegung reduzieren» oder Datensparmodus: nur Standbild.
 * Cloudflare liefert statische Dateien ohne Range-Antworten (206) aus, die Safari für <video> verlangt. Darum wird die
 * Datei ganz geladen und aus dem Speicher (Blob) abgespielt. Schlägt das fehl, bleibt das Standbild stehen.
 * Tab im Hintergrund, Hero ausser Sicht oder Knopf «Video anhalten»: Video pausiert.
 */
(function () {
  'use strict';
  var box = document.getElementById('aw-hero-media'); if (!box) return;
  var btn = document.getElementById('aw-hero-pause');
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  if (navigator.connection && navigator.connection.saveData) return;
  var SRC = 'assets/video/hero-tourbillon';
  var mobile = window.matchMedia('(max-width: 760px)').matches;
  var v = null, paused = false, visible = true;

  function sync() {
    if (!v || !v.src) return;
    if (paused || document.hidden || !visible) v.pause();
    else { var p = v.play(); if (p && p.catch) p.catch(function () {}); }
  }
  function load(files) {
    var f = files.shift(); if (!f) return;
    fetch(f).then(function (r) { if (!r.ok) throw r.status; return r.blob(); }).then(function (b) {
      v.onerror = function () { URL.revokeObjectURL(v.src); load(files); };
      v.src = URL.createObjectURL(b); sync();
    }).catch(function () { load(files); });
  }
  function build() {
    v = document.createElement('video');
    v.muted = true; v.defaultMuted = true; v.loop = true; v.playsInline = true; v.preload = 'auto';
    v.setAttribute('muted', ''); v.setAttribute('playsinline', ''); v.tabIndex = -1;
    var files = [SRC + (mobile ? '-720' : '') + '.mp4'];
    if (!mobile && v.canPlayType('video/webm; codecs="vp9"') === 'probably') files.unshift(SRC + '.webm');
    // Knopf erst zeigen, wenn wirklich etwas läuft
    v.addEventListener('playing', function () { v.classList.add('is-on'); if (btn) btn.hidden = false; }, { once: true });
    box.appendChild(v);
    if ('IntersectionObserver' in window) new IntersectionObserver(function (e) { visible = e[e.length - 1].isIntersecting; sync(); }).observe(box);
    load(files);
  }
  if (btn) btn.addEventListener('click', function () {
    paused = !paused;
    btn.setAttribute('aria-pressed', String(paused));
    btn.querySelector('span').textContent = paused ? 'Video fortsetzen' : 'Video anhalten';
    sync();
  });
  document.addEventListener('visibilitychange', sync);

  // erst nach dem Intro bzw. nach dem Laden starten
  var started = false;
  function start() { if (started) return; started = true; build(); }
  if (document.documentElement.getAttribute('data-intro') === 'full') { window.addEventListener('aw-intro-done', start, { once: true }); setTimeout(start, 13000); }
  else if (document.readyState === 'complete') start(); else window.addEventListener('load', start, { once: true });
})();
