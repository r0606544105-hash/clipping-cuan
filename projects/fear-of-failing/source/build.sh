#!/bin/sh
# mux picture + mix, refresh the contact sheet from the encoded film
set -e
O=../output/fear-of-failing_9x16.mp4
ffmpeg -v error -y -i ../output/picture.mp4 -i ../audio/mix.wav -c:v copy -c:a aac -b:a 192k -ar 48000 -t 20 -movflags +faststart $O
python3 sheet.py ../review/contact-sheet.jpg 0 20 .25 10 180 $O
