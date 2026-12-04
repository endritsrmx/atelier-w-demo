#!/bin/bash
set -e
cd "$(dirname "$0")"
for k in 16x9 9x16; do
  M=out/master-$k.mp4
  ffmpeg -hide_banner -loglevel error -y -i $M -c:v libx264 -preset slow -crf 21 -profile:v high -level 4.1 -pix_fmt yuv420p -g 50 -keyint_min 25 -an -movflags +faststart -tag:v avc1 pack/atelier-aw-hero-$k.mp4
  ffmpeg -hide_banner -loglevel error -y -i $M -c:v libvpx-vp9 -crf 34 -b:v 0 -row-mt 1 -deadline good -cpu-used 2 -g 50 -pix_fmt yuv420p -an pack/atelier-aw-hero-$k.webm
  ffmpeg -hide_banner -loglevel error -y -i $M -frames:v 1 -q:v 3 pack/atelier-aw-hero-$k-poster.jpg
done
ls -la pack
