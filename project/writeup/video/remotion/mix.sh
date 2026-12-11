#!/bin/sh
# Mix the ElevenLabs music bed and sound cues into the rendered video.
# Cue times (s) follow the scene frames in src/Demo.tsx at 60 fps.
set -e
cd "$(dirname "$0")"
A=public/audio
W="0.0 4.0 28.0 36.0 44.0 53.0 60.0 67.0"   # whoosh: scene changes
C="13.0 22.67"                               # click: variant dropdown changes (explorer)
E="14.67"                                    # alert: red unauthorized calls light up
in="-i out/canary_shield_demo.mp4 -i $A/music.mp3"; n=2; f=""; mixin="[m]"
add() { in="$in -i $A/$1"; d=$(awk "BEGIN{print int($2*1000)}"); f="$f[$n:a]adelay=$d|$d,volume=$3[c$n];"; mixin="$mixin[c$n]"; n=$((n+1)); }
for t in $W; do [ "$t" = 0.0 ] && continue; add sfx_whoosh.mp3 $t 0.5; done
for t in $C; do add sfx_click.mp3 $t 0.9; done
for t in $E; do add sfx_alert.mp3 $t 0.6; done
k=$((n-1))
ffmpeg -y -v error $in -filter_complex "[1:a]atrim=0:72,afade=t=in:d=1,afade=t=out:st=69.5:d=2.5,volume=0.7[m];$f${mixin}amix=inputs=$k:normalize=0,alimiter=limit=0.95[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -shortest out/canary_shield_demo_audio.mp4
echo "wrote out/canary_shield_demo_audio.mp4"
