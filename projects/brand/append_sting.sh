#!/usr/bin/env bash
# Append the 2 s STILLRISE logo sting to a finished 9:16 60 fps episode.
# usage: brand/append_sting.sh input.mp4 output.mp4
set -euo pipefail
STING="$(dirname "$0")/stillrise/stillrise_logo_sting_9x16.mp4"
ffmpeg -hide_banner -loglevel error -y -i "$1" -i "$STING" -filter_complex \
  "[0:v]fps=60,scale=1080:1920,setsar=1[v0];[1:v]fps=60,scale=1080:1920,setsar=1[v1];[0:a]aresample=48000[a0];[1:a]aresample=48000[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]" \
  -map "[v]" -map "[a]" -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart "$2"
