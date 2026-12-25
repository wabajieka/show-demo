#!/usr/bin/env bash
# 部署前自检（只读，不联网、不下载）
set -uo pipefail
HERE="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
cd "$HERE"
[ -f config.env ] && . ./config.env
ROBOT_IP="${ROBOT_IP:-192.168.0.127}"
GO2RTC_HOST="${GO2RTC_HOST:-127.0.0.1}"

OK=1
say() { printf '  %-24s %s\n' "$1" "$2"; }

echo "== 环境 =="
arch="$(uname -m)"
if [ "$arch" = "x86_64" ]; then say "CPU 架构" "x86_64 ✓"; else say "CPU 架构" "$arch（go2rtc 为 amd64 静态二进制，不匹配）"; OK=0; fi
if [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then say "图形会话" "DISPLAY=${DISPLAY:-} WAYLAND=${WAYLAND_DISPLAY:-}"; else say "图形会话" "无 DISPLAY（需要图形桌面才能开浏览器）"; fi

echo "== 文件 =="
for f in app/main-screen-v3-gold.html app/urdf-full.js app/urdf-mid.js bin/go2rtc; do
  if [ -s "$HERE/$f" ]; then say "$f" "OK ($(du -h "$HERE/$f" | cut -f1))"; else say "$f" "缺失"; OK=0; fi
done
if [ -x "$HERE/bin/go2rtc" ]; then say "go2rtc +x" "OK"; else say "go2rtc +x" "没有执行权限（chmod +x bin/go2rtc）"; OK=0; fi

echo "== 浏览器 =="
B=""
for c in google-chrome google-chrome-stable chromium chromium-browser microsoft-edge microsoft-edge-stable firefox; do
  if command -v "$c" >/dev/null 2>&1; then B="$c"; break; fi
done
if [ -n "$B" ]; then say "浏览器" "$B ✓"; else say "浏览器" "未找到（需要 Chrome/Chromium/Edge/Firefox）"; OK=0; fi

echo "== 网络（只探测，不发控制命令） =="
if timeout 2 bash -c "</dev/tcp/$ROBOT_IP/8000" >/dev/null 2>&1; then
  say "控制后端 $ROBOT_IP:8000" "可达 ✓"
else
  say "控制后端 $ROBOT_IP:8000" "不可达（页面会显示离线状态，孪生仍可用）"
fi
if timeout 2 bash -c "</dev/tcp/$ROBOT_IP/8554" >/dev/null 2>&1; then
  say "RTSP $ROBOT_IP:8554" "可达 ✓"
else
  say "RTSP $ROBOT_IP:8554" "不可达（视频会显示 NO SIG）"
fi

echo "== 本地端口 =="
if timeout 0.5 bash -c "</dev/tcp/127.0.0.1/1984" >/dev/null 2>&1; then
  say "本机 1984" "已被占用（已有 go2rtc 或其它服务，start.sh 会复用）"
else
  say "本机 1984" "空闲"
fi

echo
if [ "$OK" = "1" ]; then
  echo "结论：可以部署。执行 ./setup.sh 配置 IP（可选），然后 ./start.sh"
else
  echo "结论：缺少必要项，先补齐上面标出的项目再运行。"
  exit 1
fi
