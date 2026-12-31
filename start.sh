#!/bin/bash
# Starts Local Tutor and opens it in the browser. Stop with Ctrl+C.
set -e
cd "$(dirname "$0")"
PORT="${PORT:-3000}"
stop() { echo "Local Tutor did not start: $1" >&2; exit 1; }
for tool in uv npm ffmpeg; do
  command -v "$tool" >/dev/null || stop "$tool is missing. Install it with: brew install ${tool/npm/node}"
done
if [ ! -x ear/.venv/bin/python ]; then
  uv venv --python 3.12 ear/.venv || stop "could not create the Python environment. See the error above."
fi
# Install and build only when something changed: fewer writes to the SSD.
if [ ear/requirements.txt -nt ear/.venv/.installed ]; then
  uv pip install -q --python ear/.venv/bin/python -r ear/requirements.txt || stop "the Python packages did not install. See the error above."
  touch ear/.venv/.installed
fi
# Downloads what is missing (the first time: about 12, 6 or 4 GB, by the size in ear/models.py), then works offline.
ear/.venv/bin/python ear/download.py || stop "the models are not ready. See the error above. If a download stopped, start again and it continues."
# npm writes this hidden file at the end, so an interrupted install does not have it.
if [ ! -f node_modules/.package-lock.json ] || [ package-lock.json -nt node_modules/.package-lock.json ]; then
  npm ci || stop "the Node packages did not install. See the error above."
fi
if [ ! -f dist/index.html ] || [ -n "$(find src index.html tailwind.config.js package.json -newer dist/index.html | head -1)" ]; then
  npm run build --silent || stop "the page did not build. See the error above."
fi
(until curl -s -o /dev/null "http://127.0.0.1:$PORT/api/state"; do kill -0 $$ 2>/dev/null || exit; sleep 0.5; done; open "http://localhost:$PORT") &
# MallocLargeCache=0: macOS gives freed memory back at once, instead of keeping it for this process.
exec env MallocLargeCache=0 ear/.venv/bin/python -m uvicorn server:app --app-dir ear --host 127.0.0.1 --port "$PORT" --log-level warning --timeout-graceful-shutdown 5
