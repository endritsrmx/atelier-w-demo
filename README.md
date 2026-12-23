# Atelier AW – Website-Demonstration (statisch)

Reines HTML, CSS und JavaScript – ohne Framework, ohne Build-Schritt, ohne externe Dienste.
Die Seite läuft direkt im Browser oder auf jedem statischen Hosting (GitHub Pages, auch im Unterordner). Alle Pfade sind relativ.

## Seiten

```
index.html               Startseite: Hero mit Bildwechsel, Bereiche (Teaser), Anlässe, Atelier
modelle.html             AW-Classico, AW-Classico Titanio, AW-Sport, Personalisiert; Anlässe, Materialien,
                         Galerie (Beispielbilder), «Aus dem Atelier» (echte Fotos)
konfigurator.html        Konfigurator (Modell, Gehäuse, Zifferblatt, Indizes, Zeiger, Armband, Boden, Rotor)
sofort-verfuegbar.html   fertige Uhren zum Reservieren
projekte.html            Tourbillon-Kleinserie (max. 10 Stück)
zubehoer.html            Uhrenboxen und Uhrenbeweger
ablauf.html              Ablauf und häufige Fragen
kontakt.html             Anfrageformular (Demo, kein Versand)
impressum.html, datenschutz.html   rechtliche Seiten (teilweise Platzhalter)
```

## Assets

```
assets/css/styles.css        Grundlagen, Header, Intro-Gerüst, Zustände, Hover-Regeln
assets/css/site.css          Seitenrahmen und gemeinsame Bausteine der Unterseiten
assets/css/sections.css      Abschnitte der Unterseiten (Modelle, Projekte, Zubehör usw.)
assets/css/hero-video.css    Hero der Startseite (Bildwechsel, Pause-Knopf)
assets/css/konfig-mobile.css Konfigurator auf dem Handy (Schritte als Tabs)
assets/js/intro.js           Intro-Animation (siehe unten)
assets/js/hero-video.js      Bildwechsel im Hero (siehe unten)
assets/js/app.js             Menü, Konfigurator, Anfrageformular, FAQ
assets/js/konfig-mobile.js   Schritt-Navigation des Konfigurators auf dem Handy
assets/js/slider.js          Anlässe-Slider (Modelle)
assets/img/echt/             echte Fotos aus dem Atelier (ohne Kennzeichnung)
assets/img/modelle/, assets/img/*.webp   erzeugte Beispielbilder (immer mit «Beispielbild» gekennzeichnet)
assets/img/konfigurator/     runde Vorschaubilder für Zifferblatt-Ausführung und Indizes
assets/img/zubehoer/         Produktbilder Uhrenboxen und Uhrenbeweger
assets/img/og/               Vorschaubilder für soziale Netzwerke (1200 × 630, JPG)
assets/video/                Fräsvideo für den Hero (mp4 + Poster)
assets/fonts/                Cormorant Garamond und Source Sans 3 (WOFF2, lokal, OFL)
assets/logo/                 Original-Logo (SVG, unverändert)
assets/icons/                Favicon und Apple-Touch-Icon
```

### Bildnamen

- Endung `-1x1`, `-4x3`, `-5x4`, `-16x9`: Seitenverhältnis.
- Jedes Foto gibt es gross (1440, 1280, 1024 oder 960 px) und klein (`-720` oder `-480`), alle als WebP ohne EXIF-/GPS-Daten.
- Neu in dieser Runde unter `assets/img/echt/`: `hero-tourbillon-1x1`, `hero-aw-sport-1x1`, `hero-oktagon-blau-1x1`, `hero-rotor-1x1`, `tourbillon-gruen-1x1`, `verein-rot-blau-16x9`, `atelier-aw-sport-rot-1x1`, `atelier-aw-sport-blau-1x1`, `atelier-oktagon-blau-1x1`, `atelier-tourbillon-gruen-1x1`, `box-vintage-hahnentritt-4x3`, `box-leder-braun-4x3`.
- Neue Bilder: Original ausserhalb von `site/` lassen, mit Pillow o. ä. zuschneiden, als WebP (Qualität ~80) ohne Metadaten speichern, beide Grössen ablegen.

## Hero (Startseite)

Tourbillon-Video als Loop (14 s, ohne Ton), gesteuert von **`assets/js/hero-video.js`**.

| Datei in `assets/video/` | Zweck |
|---|---|
| `hero-tourbillon.webm`, `hero-tourbillon.mp4` | Desktop, 1920×1080 (WebM zuerst, MP4 als Ersatz) |
| `hero-tourbillon-720.mp4` | Handy bis 760 px, 720×720 |
| `hero-tourbillon-poster.webp`, `hero-tourbillon-poster-720.webp` | Standbild (Bild 0 des Videos), steht direkt im HTML |

- Das Video lädt erst nach dem Intro und pausiert im Hintergrund-Tab, ausserhalb des Sichtbereichs und über den Knopf «Video anhalten».
- «Bewegung reduzieren» oder Datensparmodus: nur das Standbild, das Video wird nicht geladen.
- Cloudflare beantwortet Range-Anfragen nicht mit 206, Safari braucht das aber für `<video>`. Darum lädt das Skript die ganze Datei und spielt sie aus dem Speicher ab.
- Der frühere Bildwechsel (Fotos und Fräsvideo) liegt in der Git-Historie. Seine Dateien `hero-*-1x1` und `hero-fraesen-*` sind noch vorhanden, aber nicht mehr eingebunden.

## Intro

Gesteuert von **`assets/js/intro.js`**: Explosionszeichnung, die Komponenten (Armband, Werk, Gehäuse, Krone, Zifferblatt, Zeiger) fügen sich zur fertigen Uhr zusammen. Oben in der Datei steht die Tabelle `T` (Sekunden):

```js
var T = {
  stageIn:  [0.00, 0.60], // Bühne blendet ein
  arrive:   [0.15, 2.10], // Komponenten schweben nacheinander ein (siehe PARTS.a)
  guide:    [0.60, 1.60], // feine Montagelinie
  assemble: [2.30, 4.60], // Komponenten fügen sich zusammen (siehe PARTS.m)
  glass:    [4.45, 5.15], // Lichtreflex über das Saphirglas
  hands:    [4.55, 5.45], // Zeiger laufen auf 10:10
  tagline:  [5.05, 5.65], // «Jede Uhr ein Unikat.»
  progress: [0.20, 5.60], // Fortschrittslinie
  out:      [5.95, 7.15]  // Logo fliegt in den Header, Crossfade zur Startseite
};
```

- Jede Phase ist `[Beginn, Ende]`; die Gesamtdauer ist `T.out[1]` (7,15 s).
- `PARTS` legt pro Komponente Startversatz (`x`, `y`), Drehung (`r`), Ankunft (`a`) und Montage (`m`) fest. `LABELS` sind die Beschriftungen der Fortschrittslinie, `SHORT` die kurze Variante.

| Fall | Verhalten |
|---|---|
| erster Aufruf in der Browser-Sitzung | volles Intro, Knopf «Überspringen», Escape überspringt ebenfalls |
| weitere Aufrufe in derselben Sitzung | kein Intro (Merker `aw-intro-seen` im sessionStorage) |
| «Bewegung reduzieren» | nur kurze Einblendung des Logos |
| JavaScript deaktiviert | kein Intro, Seite sofort lesbar |

Zum erneuten Testen: privates Fenster oder `sessionStorage.clear()` in der Konsole.

## Konfigurator

Logik und Daten in **`assets/js/app.js`** (oben in der Datei):

- `SHOW_PERSONALISATION = false` blendet Zifferblatt-Text und Gravur aus (Simones Wunsch). Auf `true` setzen, um beides wieder anzuzeigen – inklusive Mobil-Schritt «Gravur» und Zeilen in der Zusammenfassung.
- `MODELS`: `classicostahl` (AW-Classico, Edelstahl, 36/40 mm), `classico` (AW-Classico Titanio, 36/39 mm), `wsport` (AW-Sport, Stahl oder schwarz PVD, nur Stahlarmband). Der interne Schlüssel `wsport` bleibt aus Kompatibilitätsgründen (Links `?modell=wsport`).
- `BASE = 495` ist der Grundpreis; der farbige Rotor kostet +35.
- Weitere Listen: `DIALS`, `FINISH` (Sonnenschliff, Struktur), `IDX` (Indizes rund, rechteckig, römisch), `HCOL` und `HSHAPE` (Zeigerfarbe und -form).

## Vor dem Livegang

- `noindex, nofollow` steht auf allen Seiten (Demo). Vor dem Livegang entfernen und eine `robots.txt` sowie `sitemap.xml` ergänzen.
- `canonical`, `og:url` und `og:image` zeigen auf `https://endritsrmx.github.io/atelier-w-demo/`. Bei eigener Domain alle Vorkommen ersetzen.
- Die Startseite enthält strukturierte Daten (JSON-LD `LocalBusiness`) mit Name, Adresse, E-Mail und Telefon.
- Die E-Mail-Adresse `info@atelieraw.com` funktioniert laut Simone noch nicht.
- Impressum und Datenschutz: Rechtsform, UID/MWST, Handelsregister, Hosting, Datenschutzkontakt und Stand sind Platzhalter (`[[…]]`). Rechtlich prüfen lassen.

## Grenzen der Demo

- Das Anfrageformular sendet nichts; keine Cookies, kein localStorage. Die Logo-Datei wird nicht hochgeladen.
- Bilder mit «Beispielbild» sind erzeugte Beispielbilder und keine Kundenaufträge.

## Technik und Barrierefreiheit

- Animationen über `transform` und `opacity`; `prefers-reduced-motion` wird überall respektiert.
- Hover-Effekte nur bei Maus/Trackpad; auf Touch gibt es `:active`-Rückmeldung.
- Skip-Link, sichtbarer Fokus (`:focus-visible`), echte Buttons und Radio-Gruppen, Live-Regionen, Fehlermeldungen mit `aria-invalid`/`aria-describedby`.
- Bilder mit `width`/`height` (kein Layout-Springen), `loading="lazy"` unterhalb des sichtbaren Bereichs, `decoding="async"`.
