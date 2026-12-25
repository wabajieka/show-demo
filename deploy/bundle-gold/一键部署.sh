#!/usr/bin/env bash
# 黑金典藏版 · 一键部署脚本（Ubuntu 22.04 x86_64，全程离线，不下载、不装 Python 包）
# 用法：
#   ./一键部署.sh
#   ./一键部署.sh --robot-ip 192.168.0.127 --lod full
#   ./一键部署.sh --no-browser      SSH 场景：不尝试立即开浏览器
#   ./一键部署.sh --no-autostart    不写登录自启
set -euo pipefail

HERE="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
cd "$HERE"

ROBOT_IP=""
LOD=""
BIND_IP=""
GO2RTC_HOST=""
AUTO_BROWSER=1
AUTOSTART=1

usage() {
  cat <<'EOF'
用法: ./一键部署.sh [选项]
  --robot-ip IP     机器人控制后端/RTSP 所在主机（默认读 config.env，初始 192.168.0.127）
  --lod full|mid    强制模型精度（默认自动：FPS 不足时自动降 mid）
  --bind IP         go2rtc 监听地址（默认 127.0.0.1；跨机浏览器访问时用 0.0.0.0）
  --go2rtc-host H   浏览器访问 go2rtc 的地址（默认 127.0.0.1）
  --no-browser      不立即尝试打开浏览器（SSH 场景）
  --no-autostart    不写 ~/.config/autostart 登录自启
  -h, --help        显示本帮助
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --robot-ip)    ROBOT_IP="${2:?缺值}"; shift 2 ;;
    --lod)         LOD="${2:?缺值}"; shift 2 ;;
    --bind)        BIND_IP="${2:?缺值}"; shift 2 ;;
    --go2rtc-host) GO2RTC_HOST="${2:?缺值}"; shift 2 ;;
    --no-browser)  AUTO_BROWSER=0; shift ;;
    --no-autostart) AUTOSTART=0; shift ;;
    -h|--help)     usage; exit 0 ;;
    *) echo "未知参数: $1" >&2; usage; exit 1 ;;
  esac
done

echo "== 黑金典藏版 · 一键部署 =="

# ---------- 0) 基本检查 ----------
if [ "$(uname -m)" != "x86_64" ]; then
  echo "[x] 需要 x86_64 机器（当前 $(uname -m)）" >&2; exit 1
fi
for f in app/main-screen-v3-gold.html app/urdf-full.js app/urdf-mid.js bin/go2rtc setup.sh start.sh stop.sh; do
  [ -s "$f" ] || { echo "[x] 缺少文件：$f（部署包不完整）" >&2; exit 1; }
done
chmod +x ./*.sh bin/go2rtc 2>/dev/null || true

if [ -r /etc/os-release ]; then
  . /etc/os-release
  [ "${VERSION_ID:-}" = "22.04" ] || echo "[!] 当前系统 ${PRETTY_NAME:-unknown}（脚本按 Ubuntu 22.04 验证，其它版本一般也能跑）"
fi

# ---------- 1) 浏览器检查（没有则离线装包内 Chrome） ----------
B=""
for c in google-chrome google-chrome-stable chromium chromium-browser microsoft-edge microsoft-edge-stable firefox; do
  if command -v "$c" >/dev/null 2>&1; then B="$c"; break; fi
done
if [ -n "$B" ]; then
  echo "[ok] 浏览器：$B"
elif [ -f extras/google-chrome-stable_current_amd64.deb ]; then
  echo "[i] 未找到浏览器，使用包内 Chrome 离线安装（可能需要 sudo 密码）..."
  ./install-chrome-offline.sh || echo "[!] Chrome 离线安装未完成；请手动安装后重跑本脚本"
else
  echo "[!] 未找到浏览器，且包里没有 extras/google-chrome-stable_current_amd64.deb"
  echo "    请安装 Chrome/Chromium 后重跑；或用其它机器浏览器访问（需要 --bind 0.0.0.0 --go2rtc-host 本机IP）"
fi

# ---------- 2) 写配置 + 登录自启 ----------
if [ -z "$ROBOT_IP" ] && [ -f config.env ]; then
  ROBOT_IP="$(sed -n 's/^ROBOT_IP=//p' config.env | head -1)"
fi
ROBOT_IP="${ROBOT_IP:-192.168.0.127}"
SETUP_ARGS=(--robot-ip "$ROBOT_IP")
[ -n "$LOD" ] && SETUP_ARGS+=(--lod "$LOD")
[ -n "$BIND_IP" ] && SETUP_ARGS+=(--bind "$BIND_IP")
[ -n "$GO2RTC_HOST" ] && SETUP_ARGS+=(--go2rtc-host "$GO2RTC_HOST")
[ "$AUTOSTART" = "1" ] && SETUP_ARGS+=(--autostart)
./setup.sh "${SETUP_ARGS[@]}"

# ---------- 3) 起 go2rtc ----------
./start.sh --no-browser

# ---------- 4) 有图形会话时立即全屏打开 ----------
if [ "$AUTO_BROWSER" = "1" ]; then
  if [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
    nohup "$HERE/start.sh" --browser-only >/dev/null 2>&1 &
    echo "[ok] 已尝试全屏打开黑金典藏版页面"
  else
    echo
    echo "[i] 当前是 SSH 会话。部署已完成，页面需要图形桌面才能显示："
    echo "    1) 用 NoMachine 连上这台机器（安装包见 extras/ 或本文档）"
    echo "    2) 登录桌面后会自动全屏打开；若没有自动打开，在终端执行："
    echo "       $HERE/start.sh --browser-only"
  fi
fi

echo
echo "页面：file://$HERE/app/main-screen-v3-gold.html"
echo "配置：$(grep -E '^(ROBOT_IP|SHOW_LOD)=' config.env | tr '\n' ' ')"
echo "go2rtc：http://127.0.0.1:1984/api/streams"
echo "停止：$HERE/stop.sh  |  打开浏览器：$HERE/start.sh --browser-only"
echo "完成。"
