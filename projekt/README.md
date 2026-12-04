# Projektmaterial ausserhalb der Website

Alles hier gehört zum Projekt, ist aber nicht Teil der Website selbst.

| Ordner | Inhalt |
|---|---|
| `design-leinwand/` | Quelle der Design-Leinwand aus claude.ai (Stand 4.12.2026): Onepage-Fassung «Atelier W» mit Konfigurator, Impressum und Datenschutz als `*.dc.html`, dazu `Bildprompts.md` (Prompts für die 10 Beispielmotive) und die Beispielbilder. Sie ist älter als die Website im Hauptordner und dient nur als Referenz |
| `werkzeuge/` | Skripte, mit denen am 7. und 8.11.2026 die erste statische Fassung aus der Leinwand erzeugt wurde: `statischer-export/build.py` mit Vorlagen, Header-CSS und dem Uhren-SVG-Generator `watch/watch_svg.py`. Archiv, siehe Warnung in `CLAUDE.md` |
| `videos/promo/` | Promo-Videos, 30 s, 1080 × 1920: `atelier-aw-promo-9x16.mp4` (ruhig) und `atelier-aw-promo-episch-9x16.mp4` |
| `videos/promo-quelle/` | Python-Skripte, mit denen die Promo-Videos gerendert wurden (Bild und Ton) |
| `videos/hero-loop/` | Hero-Loop, 12 s, 16:9 und 9:16, je MP4 und WebM mit Poster und Einbau-Anleitung. Eine verkleinerte 16:9-Fassung läuft als `assets/video/hero.mp4` |
| `videos/hero-loop-quelle/` | Skripte des Hero-Loops |
| `bildprompts-6-uhren/` | Referenzausschnitte und Prompts für sechs Zifferblatt-Varianten |

## Videos neu rendern

Voraussetzungen: Python 3 mit `numpy scipy opencv-python pillow onnx onnxruntime`, dazu `ffmpeg`. Zwei Modelle in `videos/promo-quelle/models/` legen (nicht im Repo, zu gross):

- `isnet.onnx` (Freisteller): https://github.com/danielgatis/rembg/releases/download/v0.0.0/isnet-general-use.onnx
- `RealESRGAN_x4plus.pth` (Hochskalierung): https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth

### Promo (in `videos/promo-quelle/`)

1. Freisteller: `python3 cutout.py photos_in/uhren-fotos cut`
2. Hochskalieren (x4) nach `up/`:
   - `python3 esrgan.py photos_in/uhren-fotos/2-matterhorn-tourbillon.jpg up/p2-x4.png 260,40,800,850`
   - ebenso `1-monogramm-es` → `p1` (`257,198,677,618`), `3-eishockey-blau` → `p3` (`222,75,642,495`), `4-eishockey-rot` → `p4` (`260,180,670,590`), `5-eishockey-gelb-chrono` → `p5` (`280,160,700,580`), `6-schweizerkreuz` → `p6` (`257,145,677,565`)
3. Texturen und Matterhorn-Freisteller: `python3 prep.py`
4. Ruhige Fassung: `python3 audio.py out/sound.wav`, `python3 render.py 0,1,2,3,4,5,6,7,8,9,10,11`, `./mux.sh`
5. Epische Fassung: `python3 epic_audio.py out/epic.wav`, `python3 render_epic.py 0,1,2,3,4,5,6,7,8,9`, `./mux_epic.sh`

Einzelbilder zur Kontrolle: `python3 still.py 2.8 12.5` bzw. `python3 still_epic.py 3.1 24.3` (Sekunden).

### Hero-Loop (in `videos/hero-loop-quelle/`)

Die Original-Fotos liegen nicht im Repo, sondern auf dem Mac in `privat/fotos-simone/`. Sie als `in2/` hierher kopieren, dann:

1. Sekundenzeiger entfernen: `python3 work/remove_second.py`
2. Hochskalieren mit `../promo-quelle/esrgan.py` nach `up/`: `work/classico-ohne-sekunde.png` → `up/classico-x4.png`, `in2/w-sport-stahl.png` → `up/wsport-stahl-x4.png`, `in2/w-sport-rosegold.png` → `up/wsport-rose-x4.png`, `in2/rotoren-farben.png` → `up/rotoren-x4.png`
3. Freisteller: `python3 prep_hero.py classico stahl rose rotor`
4. Rendern: `python3 hero.py 16x9` und `python3 hero.py 9x16`, dann `./encode.sh` (schreibt nach `pack/`)
