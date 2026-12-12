#!/bin/sh
# Mix the ElevenLabs music bed and sound cues into the rendered video.
# Cue times (s) follow the scene frames in src/Demo.tsx at 30 fps.
set -e
cd "$(dirname "$0")"
A=public/audio
W="13.0 18.0 22.0 29.0 37.0 47.0 61.0 71.0 79.0 88.0"   # whoosh: scene changes
C="30.33"                                    # click: request switches to question-only
E="7.33 25.33 39.8"                          # alert: losses appear, unauthorized calls light up, group FAIL
in="-i out/canary_shield_demo.mp4 -i $A/music_v4.mp3"; n=2; f=""; mixin="[m]"
add() { in="$in -i $A/$1"; d=$(awk "BEGIN{print int($2*1000)}"); f="$f[$n:a]adelay=$d|$d,volume=$3[c$n];"; mixin="$mixin[c$n]"; n=$((n+1)); }
for t in $W; do add sfx_whoosh.mp3 $t 0.5; done
for t in $C; do add sfx_click.mp3 $t 0.9; done
for t in $E; do add sfx_alert.mp3 $t 0.6; done
k=$((n-1))
ffmpeg -y -v error $in -filter_complex "[1:a]atrim=0:94,afade=t=in:d=1,afade=t=out:st=91.5:d=2.5,volume=0.9[m];$f${mixin}amix=inputs=$k:normalize=0,alimiter=limit=0.95[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -shortest out/canary_shield_demo_audio.mp4
echo "wrote out/canary_shield_demo_audio.mp4"
