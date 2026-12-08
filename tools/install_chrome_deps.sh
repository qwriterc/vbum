#!/usr/bin/env bash
# Installs every system library headless Chrome needs on Colab (Ubuntu 22.04 or 24.04).
# Idempotent and tolerant: a package missing from the distro is skipped, never fatal.
# Ubuntu 24.04 renamed many libs with a t64 suffix; we try the t64 name first, then the old one.
set -uo pipefail
export DEBIAN_FRONTEND=noninteractive

PKGS=(
  ffmpeg espeak-ng fonts-liberation ca-certificates wget xdg-utils
  libasound2t64 libatk-bridge2.0-0t64 libatk1.0-0t64 libatspi2.0-0t64
  libcairo2 libcups2t64 libdbus-1-3 libdrm2 libexpat1 libfontconfig1
  libgbm1 libglib2.0-0t64 libgtk-3-0t64 libnspr4 libnss3
  libpango-1.0-0 libpangocairo-1.0-0 libstdc++6
  libx11-6 libx11-xcb1 libxcb1 libxcomposite1 libxcursor1 libxdamage1
  libxext6 libxfixes3 libxi6 libxkbcommon0 libxrandr2 libxrender1
  libxshmfence1 libxss1 libxtst6
)

echo "apt-get update ..."
apt-get update -qq >/dev/null 2>&1 || echo "WARN apt-get update reported problems (usually harmless on Colab)"

WANT=()
for p in "${PKGS[@]}"; do
  if apt-cache show "$p" >/dev/null 2>&1; then
    WANT+=("$p")
  else
    alt="${p%t64}"
    if [ "$alt" != "$p" ] && apt-cache show "$alt" >/dev/null 2>&1; then
      WANT+=("$alt")
    else
      echo "skip: $p (not in this distro)"
    fi
  fi
done

echo "Installing ${#WANT[@]} packages ..."
if ! apt-get install -y -qq --no-install-recommends "${WANT[@]}" >/dev/null 2>&1; then
  echo "Bulk install failed, retrying one by one"
  for p in "${WANT[@]}"; do
    apt-get install -y -qq --no-install-recommends "$p" >/dev/null 2>&1 || echo "WARN could not install $p"
  done
fi

echo "Chrome/Puppeteer runtime libraries installed."
