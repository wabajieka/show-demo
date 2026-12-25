#!/usr/bin/env bash
# 打「黑金典藏版」离线部署包（开发机上执行）
# 输出：dist/show-demo-gold-ubuntu22.04-amd64.tar.gz
set -euo pipefail
ROOT="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)"
DIST="$ROOT/dist"
OUT="$DIST/show-demo-gold"
rm -rf "$OUT"
mkdir -p "$OUT/app" "$OUT/bin" "$OUT/extras"

cp "$ROOT/mockups/main-screen-v3-gold.html" "$OUT/app/"
cp "$ROOT/mockups/urdf-full.js" "$OUT/app/"
cp "$ROOT/mockups/urdf-mid.js" "$OUT/app/"
cp -a "$ROOT/mockups/logos" "$OUT/app/"
cp "$ROOT/tools/go2rtc" "$OUT/bin/go2rtc"
cp -a "$ROOT/deploy/bundle-gold/." "$OUT/"

if [ -f "$DIST/extras/google-chrome-stable_current_amd64.deb" ]; then
  cp "$DIST/extras/google-chrome-stable_current_amd64.deb" "$OUT/extras/"
fi
# 若已把 NoMachine 9.8.2 的 deb 放进 dist/extras，则一起打包
for nm in "$DIST"/extras/nomachine*.deb; do
  if [ -f "$nm" ]; then
    cp "$nm" "$OUT/extras/nomachine_9.8.2-1_amd64.deb"
    break
  fi
done

chmod +x "$OUT"/*.sh "$OUT/bin/go2rtc"
rm -rf "$OUT/run"
( cd "$OUT" && sha256sum app/main-screen-v3-gold.html app/urdf-full.js app/urdf-mid.js app/logos/*.png bin/go2rtc > SHA256SUMS )

TAR="$DIST/show-demo-gold-ubuntu22.04-amd64.tar.gz"
tar -C "$DIST" -czf "$TAR" show-demo-gold
echo "OK: $TAR ($(du -h "$TAR" | cut -f1))"
