#!/usr/bin/env bash
# Verifies the Chrome binaries Puppeteer downloaded can load all their shared libraries.
# Exit 0 = ready to render. Exit 1 = prints exactly which .so files are missing.
set -uo pipefail
CACHE="${PUPPETEER_CACHE_DIR:-$HOME/.cache/puppeteer}"
BINS=$(find "$CACHE" -type f \( -name chrome -o -name chrome-headless-shell \) 2>/dev/null)
if [ -z "$BINS" ]; then
  echo "No Puppeteer Chrome found in $CACHE. Run: npm install"
  exit 1
fi
BAD=0
for b in $BINS; do
  MISS=$(ldd "$b" 2>/dev/null | grep "not found" | awk '{print $1}' | sort -u)
  if [ -n "$MISS" ]; then
    echo "MISSING libraries for $b:"
    echo "$MISS" | sed 's/^/  /'
    BAD=1
  else
    echo "OK  $b"
  fi
done
if [ $BAD -ne 0 ]; then
  echo "Fix: bash tools/install_chrome_deps.sh"
fi
exit $BAD
