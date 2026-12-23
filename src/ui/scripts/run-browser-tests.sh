#!/bin/sh
# Builds this app, serves it locally, runs the five Playwright suites against it,
# then stops the server. Works from any folder: it finds src/ui from its own path.
#
#   sh scripts/run-browser-tests.sh          (from src/ui)
#   PORT=4400 sh path/to/run-browser-tests.sh
#
# Needs Python Playwright (pip install playwright). CHROMIUM may name a browser;
# otherwise the scripts use chromium on the path, or Playwright's own Chromium.
# Exits with 1 if the build, the server check or any suite fails.

set -u
cd "$(dirname "$0")/.." || exit 1
PORT="${PORT:-4399}"
PYTHON="${PYTHON:-python3}"
export UI_BASE="http://127.0.0.1:$PORT"

if ! "$PYTHON" -c 'import playwright' 2>/dev/null; then
  echo "Python Playwright is missing: run '$PYTHON -m pip install playwright'."; exit 1
fi

echo "Building $(pwd)"
[ -x ./node_modules/.bin/vite ] || { echo "Run npm ci in $(pwd) first."; exit 1; }
npm run build >/dev/null 2>&1 || { echo "npm run build failed. Run it on its own to see why."; exit 1; }

# Start vite itself, not through npx, so that killing $server stops the server.
./node_modules/.bin/vite preview --host 127.0.0.1 --port "$PORT" --strictPort >/dev/null 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null' EXIT INT TERM

# Wait for the server, and check that it serves this app on a deep route.
ok=0
for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do
  if curl -fs "$UI_BASE/courses/data-literacy" 2>/dev/null | grep -q '<title>Commons prototype</title>'; then ok=1; break; fi
  sleep 0.5
done
if [ "$ok" != 1 ]; then
  echo "No Commons prototype at $UI_BASE. Is port $PORT taken? Try PORT=4400."; exit 1
fi
echo "Serving at $UI_BASE"

failed=""
for suite in learning-audit combined-admin-audit learning-smoke-replay scenario-regression click-audit; do
  echo "== $suite"
  "$PYTHON" "scripts/$suite.py" || failed="$failed $suite"
done

if [ -n "$failed" ]; then echo "FAILED:$failed"; exit 1; fi
echo "All five suites passed."
