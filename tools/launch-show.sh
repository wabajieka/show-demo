#!/usr/bin/env bash
# 大屏演示一键启动：起 go2rtc 视频网关（如未运行）→ 用 Chrome 打开页面
# 用法：./launch-show.sh            （默认按性能自动选 full / mid）
#       SHOW_LOD=full ./launch-show.sh   （强制全分辨率）
set -euo pipefail
DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$DIR"

# 1) 视频网关（RTSP → WebRTC），已经在跑就不重复起
if ! pgrep -f "$DIR/tools/go2rtc" >/dev/null 2>&1; then
  nohup "$DIR/tools/go2rtc" -config "$DIR/tools/go2rtc.yaml" >"$DIR/tools/go2rtc.log" 2>&1 &
  sleep 1
fi

# 2) 页面地址
URL="file://$DIR/mockups/main-screen-v2.html"
if [ -n "${SHOW_LOD:-}" ]; then URL="$URL?lod=${SHOW_LOD}"; fi

# 3) 浏览器
CHROME="$(command -v google-chrome || command -v google-chrome-stable || command -v chromium || command -v chromium-browser || true)"
if [ -z "$CHROME" ]; then
  echo "没找到 Chrome/Chromium，请手动打开：$URL"
  exit 0
fi

# 4) 浏览器参数：file:// 页面需要读取控制后端的 REST 步骤接口（后端没开 CORS），
#    用独立 profile + --disable-web-security 放开，不改后端、也不影响系统 Chrome
PROFILE="$DIR/tools/chrome-profile"
CHROME_FLAGS=(--user-data-dir="$PROFILE" --disable-web-security --start-fullscreen)

# 5) 走默认 GPU（不要强制 NVIDIA / --use-angle=gl：混合显卡桌面会话会致 GPU 进程初始化失败，WebGL2 不可用）
exec "$CHROME" "${CHROME_FLAGS[@]}" "$URL"
