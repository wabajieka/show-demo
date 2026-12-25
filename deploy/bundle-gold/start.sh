#!/usr/bin/env bash
# 黑金典藏版 · 大屏启动脚本（Ubuntu 22.04）
# 作用：1) 启动 go2rtc 视频网关（已在跑就复用） 2) 全屏打开黑金典藏版页面
# 完全本地运行，不联网、不下载、不需要 root。
# 用法：
#   ./start.sh                 启动 go2rtc + 全屏打开黑金版页面
#   ./start.sh --no-browser    只启动 go2rtc（SSH / 一键部署用）
#   ./start.sh --browser-only  只开全屏浏览器（在 NoMachine 桌面里用）
set -euo pipefail

HERE="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
cd "$HERE"

[ -f config.env ] && . ./config.env
ROBOT_IP="${ROBOT_IP:-192.168.0.127}"
GO2RTC_HOST="${GO2RTC_HOST:-127.0.0.1}"
SHOW_LOD="${SHOW_LOD:-}"

MODE="all"
case "${1:-}" in
  --no-browser)   MODE="no-browser" ;;
  --browser-only) MODE="browser-only" ;;
  "")             MODE="all" ;;
  *) echo "未知参数: $1（可用：--no-browser / --browser-only）" >&2; exit 1 ;;
esac

port_open() { timeout 0.4 bash -c "</dev/tcp/127.0.0.1/$1" >/dev/null 2>&1; }

mkdir -p run
PIDFILE="$HERE/run/go2rtc.pid"

# ---------- 1) go2rtc ----------
if [ "$MODE" != "browser-only" ]; then
  if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
    echo "[go2rtc] 已在运行 (pid $(cat "$PIDFILE"))"
  elif port_open 1984; then
    echo "[go2rtc] 1984 端口已有服务在监听，直接复用"
  else
    nohup "$HERE/bin/go2rtc" -config "$HERE/go2rtc.yaml" > "$HERE/go2rtc.log" 2>&1 &
    echo $! > "$PIDFILE"
    for _ in $(seq 1 50); do
      port_open 1984 && break
      sleep 0.1
    done
    if port_open 1984; then
      echo "[go2rtc] 已启动 (pid $(cat "$PIDFILE"))"
    else
      echo "[go2rtc] 启动失败，查看日志：$HERE/go2rtc.log" >&2
    fi
  fi
fi

# ---------- 2) 页面地址（黑金典藏版） ----------
URL="file://$HERE/app/main-screen-v3-gold.html?api=${ROBOT_IP}&go2rtc=${GO2RTC_HOST}"
if [ -n "$SHOW_LOD" ]; then URL="${URL}&lod=${SHOW_LOD}"; fi
# 演示视频（假视频）：SHOW_VIDEO 指定路径，或自动发现 app/demo.mp4 / demo.mp4
SHOW_VIDEO="${SHOW_VIDEO:-}"
if [ -z "$SHOW_VIDEO" ]; then
  # 实时流优先：机器人 RTSP 端口可达就直接走 go2rtc 实时流；
  # 只有连不上时才用本地演示视频兜底。
  if timeout 1.2 bash -c "</dev/tcp/${ROBOT_IP}/8554" >/dev/null 2>&1; then
    echo "[视频] RTSP ${ROBOT_IP}:8554 可达 → 使用实时视频流"
  else
    for f in "$HERE/app/demo.mp4" "$HERE/demo.mp4"; do
      if [ -s "$f" ]; then SHOW_VIDEO="$f"; echo "[视频] RTSP 不可达 → 使用演示视频 $f"; break; fi
    done
  fi
fi
if [ -n "$SHOW_VIDEO" ]; then URL="${URL}&video=${SHOW_VIDEO}"; fi
echo "[页面] $URL"

if [ "$MODE" = "no-browser" ]; then exit 0; fi

# ---------- 3) 浏览器 ----------
if [ -z "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
  echo "当前没有图形会话（SSH 登录）。" >&2
  echo "请通过 NoMachine 登录桌面后执行：$HERE/start.sh --browser-only" >&2
  echo "（或在桌面里双击 show-demo.desktop）" >&2
  exit 2
fi

CHROME_BIN=""
for c in google-chrome google-chrome-stable chromium chromium-browser microsoft-edge microsoft-edge-stable; do
  if command -v "$c" >/dev/null 2>&1; then CHROME_BIN="$c"; break; fi
done

if [ -n "$CHROME_BIN" ]; then
  # file:// 页面读取控制后端 REST（后端未开 CORS）：独立 profile + 放开 web 安全，仅此展示进程
  CHROME_PROFILE="${CHROME_PROFILE:-$HERE/run/chrome-profile}"
  mkdir -p "$CHROME_PROFILE"
  CHROME_FLAGS=(--user-data-dir="$CHROME_PROFILE" --disable-web-security --start-fullscreen)
  # 有 NVIDIA 显卡时强制走独显（全分辨率更流畅）
  if command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi -L >/dev/null 2>&1; then
    exec env __NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia \
      "$CHROME_BIN" "${CHROME_FLAGS[@]}" --use-angle=gl "$URL"
  else
    exec "$CHROME_BIN" "${CHROME_FLAGS[@]}" "$URL"
  fi
fi

# 没有 Chrome 系浏览器时用 Firefox（普通窗口打开，桌面里按 F11 全屏/退出；kiosk 下按键被吞且会挡住桌面，不再用）
if command -v firefox >/dev/null 2>&1; then
  exec firefox --new-window "$URL"
fi

echo "未找到 Chrome / Chromium / Edge / Firefox。" >&2
echo "请手动用浏览器打开上面的地址，或先安装浏览器。" >&2
exit 1
