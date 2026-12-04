#!/bin/bash
set -e
cd "$(dirname "$0")"
ls out/scenes/[0-9][0-9].mp4 | sort | sed "s/^/file '/; s/\$/'/; s#file 'out/scenes/#file '#" > out/scenes/list.txt
ffmpeg -hide_banner -loglevel error -y -f concat -safe 0 -i out/scenes/list.txt -c copy out/video-only.mp4
J=$(ffmpeg -hide_banner -i out/sound.wav -af loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/{/,/}/p')
MI=$(echo "$J" | python3 -c "import json,sys;d=json.load(sys.stdin);print(d['input_i'],d['input_tp'],d['input_lra'],d['input_thresh'],d['target_offset'])")
read II ITP ILRA ITH OFF <<< "$MI"
ffmpeg -hide_banner -loglevel error -y -i out/video-only.mp4 -i out/sound.wav -map 0:v -map 1:a -c:v copy \
  -af "loudnorm=I=-16:TP=-1.5:LRA=11:measured_I=$II:measured_TP=$ITP:measured_LRA=$ILRA:measured_thresh=$ITH:offset=$OFF:linear=true,aresample=48000" \
  -c:a aac -b:a 192k -ar 48000 -shortest -movflags +faststart out/atelier-aw-promo-9x16.mp4
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,r_frame_rate,nb_frames -of compact out/atelier-aw-promo-9x16.mp4
