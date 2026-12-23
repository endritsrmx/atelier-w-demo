# Atelier AW – Website-Demonstration

Statische Demo-Website für «Atelier AW», ein Schweizer Atelier für personalisierte Uhren (Vereine, Unternehmen, private Anlässe). Kein Shop: Der erste Schritt ist immer eine Anfrage.

## Technik

- Reines HTML, CSS und JavaScript. Kein Framework, kein Build-Schritt, keine externen Dienste oder CDNs.
- Schriften lokal in `assets/fonts` (Cormorant Garamond, Source Sans 3, OFL).
- Veröffentlichung: Cloudflare Worker `atelier-w-demo` baut automatisch aus `main` → https://atelieraw.com (Ausschlüsse in `.assetsignore`). GitHub Pages läuft parallel weiter unter https://endritsrmx.github.io/atelier-w-demo/.
- Interne Links ohne `.html` (relativ, z. B. `href="modelle"`, Startseite `./`), weil `/x.html` sonst mit 307 auf `/x` umleitet. In `404.html` absolute Pfade (`/modelle`), da sie unter beliebigen Pfaden ausgeliefert wird.
- Testen: `npx wrangler dev` im Hauptordner (liefert `/modelle` wie Cloudflare aus). `python3 -m http.server` kennt die Links ohne `.html` nicht.
- SEO: Jede Seite hat eigenen `<title>` (max. ~60 Zeichen), `description`, `canonical`, Open-Graph- und Twitter-Tags sowie JSON-LD (Start: LocalBusiness + WebSite + FAQPage aus dem sichtbaren Block «Häufige Fragen»; Unterseiten: BreadcrumbList; ablauf: FAQPage aus den sichtbaren Fragen; modelle: Produkte mit Ab-Preis). Bei Text- oder Preisänderungen das JSON-LD mitziehen. `www` leitet per Cloudflare-Redirect-Regel (301) auf atelieraw.com. `llms.txt` im Hauptordner fasst Atelier, Leistungen, Ort und wichtigste Seiten für KI-Suchdienste zusammen; bei neuen Seiten oder Preisänderungen mitziehen.

## Struktur

| Pfad | Inhalt |
|---|---|
| `*.html` | Seiten: index, modelle, konfigurator, sofort-verfuegbar, projekte, zubehoer, ablauf, kontakt, impressum, datenschutz, 404. SEO-Landingpages: uhren-mit-logo (Firmen), vereinsuhren, uhr-mit-gravur (privat), verlinkt über Startseite («Drei Anlässe», Textblock «Personalisierte Uhren aus der Schweiz») und Fusszeilen-Spalte «Anlässe» |
| `assets/css/` | `styles.css` (Grundlagen, Header, Konfigurator-Modell, Hover-Regeln) plus `site.css`, `sections.css`, `hero-video.css`, `konfig-mobile.css` |
| `assets/js/` | `app.js` (Menü, Konfigurator, Formular, FAQ), `intro.js` (Intro, Zeiten in Tabelle `T`), `slider.js`, `hero-video.js`, `konfig-mobile.js` |
| `assets/img/` | Bilder als WebP (je volle Grösse und `-720`/`-480`). `echt/` und `modelle/` sind echte Fotos, der Rest sind erzeugte Bilder |
| `assets/video/` | Hero-Video Tourbillon (Loop, 14 s; Desktop und Handy) mit Standbild |
| `README.md` | Intro-Zeiten und Konfigurator-Modell im Detail. Die Dateiliste dort beschreibt noch die frühere Onepage-Fassung |
| `projekt/` | Material ausserhalb der Website: Design-Leinwand, Werkzeuge, Videos, Bildprompts (siehe `projekt/README.md`). Wird von Pages mit ausgeliefert, ist aber nirgends verlinkt |

## Regeln aus dem Briefing

- Schweizer Rechtschreibung: immer «ss», nie «ß».
- Anrede auf der Website: ihr/euch.
- Markenname «Atelier AW». Das Logo in `assets/logo` unverändert verwenden.
- Unbestätigte Firmen- und Kontaktdaten bleiben Platzhalter im Format `[[…]]`. Nichts erfinden.
- Seit Dezember 2026 keine «Beispielbild»- oder «Demo»-Hinweise mehr auf der Website. Erzeugte Bilder nur als Ideen/Entwürfe einordnen (Hinweis im Impressum; die Galerie «Ideen für deine Uhr» auf modelle.html zeigt seit Dezember 2026 echte Fotos) und nach und nach durch echte Fotos ersetzen. Keine fremden Markenlogos, keine geschützten Uhrendesigns nachbauen, kein «Swiss Made».
- Das Anfrageformular sendet über das E-Mail-Programm (`mailto:` an info@atelieraw.com), ohne Server, Cookies oder localStorage. Seit dem Livegang (Dezember 2026) ohne `noindex`; `canonical`, `og:url` und `sitemap.xml` zeigen auf https://atelieraw.com.
- Animationen nur über `transform` und `opacity`. Hover-Effekte nur bei `(hover: hover) and (pointer: fine)`. `prefers-reduced-motion` respektieren.

## Arbeitsweise

- Jede Änderung auf einem eigenen Branch, dann Pull Request nach `main` (so bisher #6 bis #14). Pages veröffentlicht nach dem Merge automatisch.

## Nicht tun

- `projekt/werkzeuge/statischer-export/build.py` nicht auf den Hauptordner anwenden. Es erzeugt aus der Leinwand die alte Onepage-Fassung «Atelier W» und würde die heutige Website überschreiben.
- `privat/` nie committen (per `.gitignore` ausgeschlossen). Dort liegen auf dem Mac das interne Briefing und die Original-Fotos.
