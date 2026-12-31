#!/bin/bash
# Starts Local Tutor and opens it in the browser. Stop with Ctrl+C.
set -e
cd "$(dirname "$0")"
PORT="${PORT:-3000}"
if [ ! -x ear/.venv/bin/python ]; then
  uv venv --python 3.12 ear/.venv
fi
# Install and build only when something changed: fewer writes to the SSD.
if [ ear/requirements.txt -nt ear/.venv/.installed ]; then
  uv pip install -q --python ear/.venv/bin/python -r ear/requirements.txt && touch ear/.venv/.installed
fi
# Downloads what is missing (about 6 GB the first time), then works offline.
ear/.venv/bin/python ear/download.py
[ -d node_modules ] || npm install
if [ ! -f dist/index.html ] || [ -n "$(find src index.html tailwind.config.js package.json -newer dist/index.html | head -1)" ]; then
  npm run build --silent
fi
(until curl -s -o /dev/null "http://127.0.0.1:$PORT/api/state"; do sleep 0.5; done; open "http://localhost:$PORT") &
exec ear/.venv/bin/python -m uvicorn server:app --app-dir ear --host 127.0.0.1 --port "$PORT" --log-level warning
