#!/usr/bin/env bash
# 配置脚本：设置机器人 IP / go2rtc 监听地址 / 强制 LOD，并生成 go2rtc.yaml
# 纯本地操作，不联网、不下载。可在原地重复执行。
# 用法：
#   ./setup.sh --robot-ip 192.168.0.127
#   ./setup.sh --robot-ip 192.168.0.127 --go2rtc-host 192.168.0.50 --bind 0.0.0.0
#   ./setup.sh --lod full
#   ./setup.sh --autostart        为当前用户安装开机自启（登录后自动开大屏）
set -euo pipefail
HERE="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
cd "$HERE"

[ -f config.env ] && . ./config.env
ROBOT_IP="${ROBOT_IP:-192.168.0.127}"
GO2RTC_HOST="${GO2RTC_HOST:-127.0.0.1}"
BIND_IP="${BIND_IP:-127.0.0.1}"
SHOW_LOD="${SHOW_LOD:-}"
AUTOSTART=0

usage() {
  cat <<'EOF'
用法: ./setup.sh [选项]
  --robot-ip IP        机器人控制后端/RTSP 所在主机（默认 192.168.0.127）
  --go2rtc-host HOST   浏览器访问 go2rtc 的地址（默认 127.0.0.1）
  --bind IP            go2rtc 监听地址（默认 127.0.0.1；其它机器要访问改成 0.0.0.0）
  --lod full|mid|      强制 LOD（默认留空 = 自动）
  --autostart          登录后自动启动大屏（写入 ~/.config/autostart）
  -h, --help           显示本帮助
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --robot-ip)     ROBOT_IP="${2:?缺值}"; shift 2 ;;
    --go2rtc-host)  GO2RTC_HOST="${2:?缺值}"; shift 2 ;;
    --bind)         BIND_IP="${2:?缺值}"; shift 2 ;;
    --lod)          SHOW_LOD="${2:-}"; shift 2 ;;
    --autostart)    AUTOSTART=1; shift ;;
    -h|--help)      usage; exit 0 ;;
    *) echo "未知参数: $1" >&2; usage; exit 1 ;;
  esac
done

cat > config.env <<EOF
# 机器人控制后端 / RTSP 所在主机
ROBOT_IP=${ROBOT_IP}

# 浏览器访问 go2rtc 的地址（浏览器和 go2rtc 在同一台机器上就是 127.0.0.1）
GO2RTC_HOST=${GO2RTC_HOST}

# go2rtc 监听地址。浏览器在本机用 127.0.0.1；如果浏览器在别的机器上，改成 0.0.0.0
BIND_IP=${BIND_IP}

# 留空 = 自动（性能不足时自动切 mid）；可填 full 或 mid 强制
SHOW_LOD=${SHOW_LOD}
EOF

cat > go2rtc.yaml <<EOF
streams:
  monitor:
    - rtsp://${ROBOT_IP}:8554/monitor

api:
  listen: ${BIND_IP}:1984
  origin: "*"

webrtc:
  listen: ${BIND_IP}:8555

log:
  level: info
EOF

chmod +x start.sh stop.sh preflight.sh setup.sh bin/go2rtc 2>/dev/null || true

echo "已写入 config.env 与 go2rtc.yaml："
echo "  ROBOT_IP=${ROBOT_IP}  GO2RTC_HOST=${GO2RTC_HOST}  BIND_IP=${BIND_IP}  SHOW_LOD=${SHOW_LOD}"

if [ "$AUTOSTART" = "1" ]; then
  mkdir -p "$HOME/.config/autostart"
  cat > "$HOME/.config/autostart/show-demo.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=启动大屏
Comment=智能取样制样送样系统大屏演示
Exec=${HERE}/start.sh
Terminal=false
X-GNOME-Autostart-enabled=true
EOF
  cat > "$HERE/show-demo.desktop" <<EOF
[Desktop Entry]
Type=Application
Version=1.0
Name=启动大屏
Comment=智能取样制样送样系统大屏演示
Exec=${HERE}/start.sh
Terminal=false
Categories=Utility;
EOF
  echo "已设置登录自启：$HOME/.config/autostart/show-demo.desktop"
  echo "桌面快捷方式：$HERE/show-demo.desktop（可复制到桌面）"
fi
