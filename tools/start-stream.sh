#!/usr/bin/env bash
# 启动 go2rtc：把机器人的 RTSP 流转成浏览器能播的 WebRTC
# 用法: ./start-stream.sh      (Ctrl-C 停止)
set -euo pipefail
cd "$(dirname "$0")"
[[ -x ./go2rtc ]] || { echo "没有 go2rtc 可执行文件，先看看 download 是否完整" >&2; exit 1; }
exec ./go2rtc -config ./go2rtc.yaml
