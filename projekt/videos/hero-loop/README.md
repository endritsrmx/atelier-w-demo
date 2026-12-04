# Atelier AW – Hero-Loop

Nahtloser Hintergrund-Loop für die Startseite: 12 Sekunden, 25 Bilder/s, ohne Ton und ohne Text.

| Datei | Format | Einsatz |
|---|---|---|
| `atelier-aw-hero-16x9.mp4` / `.webm` | 1920 × 1080 | Desktop – linke 40 % ruhig und dunkel für die Headline |
| `atelier-aw-hero-9x16.mp4` / `.webm` | 1080 × 1920 | Handy – obere 35 % ruhig und dunkel für die Headline |
| `*-poster.jpg` | erstes Bild | Vorschaubild, solange das Video lädt |

WebM (VP9) ist kleiner, MP4 (H.264) läuft überall – beide angeben, WebM zuerst.

## Einbinden (Beispiel)

```html
<div class="hero-media">
  <video class="hero-wide" autoplay muted loop playsinline preload="metadata"
         poster="atelier-aw-hero-16x9-poster.jpg" aria-hidden="true">
    <source src="atelier-aw-hero-16x9.webm" type="video/webm">
    <source src="atelier-aw-hero-16x9.mp4" type="video/mp4">
  </video>
  <video class="hero-tall" autoplay muted loop playsinline preload="metadata"
         poster="atelier-aw-hero-9x16-poster.jpg" aria-hidden="true">
    <source src="atelier-aw-hero-9x16.webm" type="video/webm">
    <source src="atelier-aw-hero-9x16.mp4" type="video/mp4">
  </video>
</div>
```

```css
.hero-media video { width: 100%; height: 100%; object-fit: cover; display: block; }
.hero-wide { object-position: 70% 50%; }
.hero-tall { display: none; object-position: 50% 75%; }
@media (max-aspect-ratio: 4/5) { .hero-wide { display: none; } .hero-tall { display: block; } }
@media (prefers-reduced-motion: reduce) { .hero-media video { display: none; } /* Poster als Hintergrundbild zeigen */ }
```

`muted` und `playsinline` sind nötig, damit Autoplay auf iOS funktioniert.
