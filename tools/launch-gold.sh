#!/usr/bin/env bash
# 本机一键启动「黑金典藏版」大屏：
#   - 启动假数据后端（若未运行）
#   - 启动 go2rtc 视频网关（若未运行）
#   - 用 Chrome 打开黑金页面，默认带本地视频 118100664.mp4（可 SHOW_VIDEO=0 改为走 RTSP）
# 用法：
#   ./tools/launch-gold.sh
#   SHOW_LOD=mid ./tools/launch-gold.sh          # 强制中精度模型
#   SHOW_VIDEO=0 ./tools/launch-gold.sh          # 不用本地视频，走 go2rtc 的 RTSP 流
set -euo pipefail
DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$DIR"

# 1) 假数据后端（127.0.0.1:8000，REST + WS）
if ! pgrep -f "$DIR/tools/mock_backend.py" >/dev/null 2>&1; then
  nohup python3 "$DIR/tools/mock_backend.py" --port 8000 >/tmp/mock_backend.log 2>&1 &
  sleep 1
fi

# 2) 视频网关（RTSP → WebRTC / MP4 回退）
if ! pgrep -f "$DIR/tools/go2rtc" >/dev/null 2>&1; then
  nohup "$DIR/tools/go2rtc" -config "$DIR/tools/go2rtc.yaml" >"$DIR/tools/go2rtc.log" 2>&1 &
  sleep 1
fi

# 3) 页面地址（黑金版）
URL="file://$DIR/mockups/main-screen-v3-gold.html?api=127.0.0.1&go2rtc=127.0.0.1"
if [ -n "${SHOW_LOD:-}" ]; then URL="$URL&lod=${SHOW_LOD}"; fi
if [ -f "$DIR/118100664.mp4" ] && [ "${SHOW_VIDEO:-1}" = "1" ]; then
  URL="$URL&video=../118100664.mp4"
fi

# 4) 浏览器（独立 profile + 放开 file:// 读 REST 的跨域限制）
CHROME="$(command -v google-chrome || command -v google-chrome-stable || command -v chromium || command -v chromium-browser || true)"
if [ -z "$CHROME" ]; then
  echo "没找到 Chrome/Chromium，请手动打开：$URL"
  exit 0
fi
PROFILE="$DIR/tools/chrome-profile"
CHROME_FLAGS=(--user-data-dir="$PROFILE" --disable-web-security --start-fullscreen)

if command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi -L >/dev/null 2>&1; then
  exec env __NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia \
    "$CHROME" "${CHROME_FLAGS[@]}" --use-angle=gl "$URL"
else
  exec "$CHROME" "${CHROME_FLAGS[@]}" "$URL"
fi
