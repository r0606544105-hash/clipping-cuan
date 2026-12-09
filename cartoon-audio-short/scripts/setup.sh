#!/usr/bin/env bash
# Install dependencies once. Re-running is instant when everything is already there.
#   bash setup.sh            # python3 + numpy + Pillow + ffmpeg
#   bash setup.sh --whisper  # also faster-whisper (optional word timestamps)
set -e
MARK="${HOME}/.cache/cartoon-short/.deps_ok"
want_whisper=0; [ "$1" = "--whisper" ] && want_whisper=1
if [ -f "$MARK" ] && [ $want_whisper = 0 ]; then echo "deps ok (cached)"; exit 0; fi

need_py=0
python3 -c "import numpy, PIL" 2>/dev/null || need_py=1
if [ $need_py = 1 ]; then
  python3 -m pip install -q numpy Pillow 2>/dev/null || python3 -m pip install -q --break-system-packages numpy Pillow
fi
if ! command -v ffmpeg >/dev/null || ! command -v ffprobe >/dev/null; then
  if command -v apt-get >/dev/null; then (sudo -n true 2>/dev/null && SUDO=sudo || SUDO=""; $SUDO apt-get update -qq && $SUDO apt-get install -y -qq ffmpeg)
  elif command -v brew >/dev/null; then brew install ffmpeg
  else echo "Install ffmpeg manually"; exit 1; fi
fi
if [ $want_whisper = 1 ]; then
  python3 -c "import faster_whisper" 2>/dev/null || python3 -m pip install -q faster-whisper 2>/dev/null \
    || python3 -m pip install -q --break-system-packages faster-whisper || echo "faster-whisper not installed: script+pauses timing will be used"
fi
python3 -c "import numpy, PIL; print('numpy', numpy.__version__, '| Pillow', PIL.__version__)"
ffmpeg -version | head -1
mkdir -p "$(dirname "$MARK")" && touch "$MARK"
echo "deps ok"
