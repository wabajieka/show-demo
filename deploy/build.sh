#!/usr/bin/env bash
# 在开发机上打离线部署包（目标机 Ubuntu 22.04 x86_64，全程不下载）
# 输出：dist/show-demo-ubuntu22.04-amd64.tar.gz
set -euo pipefail
ROOT="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)"
DIST="$ROOT/dist"
OUT="$DIST/show-demo"
rm -rf "$OUT"
mkdir -p "$OUT/app" "$OUT/bin" "$OUT/extras"

cp "$ROOT/mockups/main-screen-v2.html" "$ROOT/mockups/main-screen-v3-gold.html" "$ROOT/mockups/main-screen-v3-light.html" "$OUT/app/"
cp "$ROOT/mockups/themes.html" "$OUT/app/"
cp "$ROOT/mockups/urdf-full.js" "$OUT/app/"
cp "$ROOT/mockups/urdf-mid.js" "$OUT/app/"
cp -a "$ROOT/mockups/logos" "$OUT/app/"
cp "$ROOT/tools/go2rtc" "$OUT/bin/go2rtc"
cp -a "$ROOT/deploy/bundle/." "$OUT/"

if [ -f "$DIST/extras/google-chrome-stable_current_amd64.deb" ]; then
  cp "$DIST/extras/google-chrome-stable_current_amd64.deb" "$OUT/extras/"
fi

chmod +x "$OUT/bin/go2rtc" "$OUT"/*.sh
( cd "$OUT" && sha256sum app/main-screen-v2.html app/main-screen-v3-gold.html app/main-screen-v3-light.html app/themes.html app/urdf-full.js app/urdf-mid.js app/logos/*.png bin/go2rtc > SHA256SUMS )

TAR="$DIST/show-demo-ubuntu22.04-amd64.tar.gz"
tar -C "$DIST" -czf "$TAR" show-demo
echo "OK: $TAR ($(du -h "$TAR" | cut -f1))"
