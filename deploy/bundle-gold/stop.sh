#!/usr/bin/env bash
# 停止 go2rtc（浏览器窗口请直接关掉）
set -euo pipefail
HERE="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
cd "$HERE"
PIDFILE="run/go2rtc.pid"
if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
  kill "$(cat "$PIDFILE")" 2>/dev/null || true
  echo "go2rtc 已停止"
else
  echo "go2rtc 未在运行"
fi
rm -f "$PIDFILE"
