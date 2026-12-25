#!/usr/bin/env bash
# rec.sh —— Linux(X11) 屏幕录制，直接输出 mp4
# 依赖：ffmpeg、xrandr（xdotool 可选，用来判断鼠标在哪块屏）
set -euo pipefail

OUT=""; MON=""; REGION=""; FPS=30; SECS=0; CODEC="auto"; CRF=20; CURSOR=1; AUDIO=""

usage() {
  cat <<'E'
用法: rec.sh [选项] 输出文件.mp4

  --list              列出所有显示器及坐标，然后退出
  --mon N             录第 N 块屏（0 开始，见 --list）；默认：鼠标所在那块
  --region WxH+X+Y    只录一块区域，例如 1920x1080+0+0
  --fps N             帧率，默认 30（录动画/视频建议 60）
  --seconds N         录 N 秒后自动停止，默认 0 = 按 Ctrl-C 停止
  --codec auto|x264|nvenc|vaapi    默认 auto（自动挑硬件编码，没有就 x264）
  --crf N             画质，默认 20（18 更清晰但更大，23 更小）
  --no-cursor         不录鼠标指针
  --audio             同时录系统声音（PulseAudio 默认输出）

例:
  ./rec.sh demo.mp4                          # 录当前屏，Ctrl-C 结束
  ./rec.sh --mon 0 --fps 60 demo.mp4         # 录 0 号屏 60fps
  ./rec.sh --region 1920x1080+2560+0 --seconds 30 demo.mp4
E
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --list) xrandr --listmonitors; exit 0 ;;
    --mon) MON="$2"; shift 2 ;;
    --region) REGION="$2"; shift 2 ;;
    --fps) FPS="$2"; shift 2 ;;
    --seconds) SECS="$2"; shift 2 ;;
    --codec) CODEC="$2"; shift 2 ;;
    --crf) CRF="$2"; shift 2 ;;
    --no-cursor) CURSOR=0; shift ;;
    --audio) AUDIO="1"; shift ;;
    -h|--help) usage; exit 0 ;;
    -*) echo "未知选项: $1" >&2; usage; exit 1 ;;
    *) OUT="$1"; shift ;;
  esac
done

[[ -n "$OUT" ]] || { usage; exit 1; }
[[ "$OUT" == *.mp4 ]] || OUT="$OUT.mp4"
command -v ffmpeg >/dev/null || { echo "没装 ffmpeg: sudo apt install ffmpeg" >&2; exit 1; }

# ---------- 1. 决定录制区域 ----------
if [[ -n "$REGION" ]]; then
  SIZE="${REGION%%+*}"; REST="${REGION#*+}"; X="${REST%%+*}"; Y="${REST#*+}"
  echo "▶ 录制选区 ${SIZE} @ (${X},${Y})"
else
  if [[ -z "$MON" ]]; then
    if command -v xdotool >/dev/null; then
      MX=$(xdotool getmouselocation --shell | sed -n 's/^X=//p')
      MY=$(xdotool getmouselocation --shell | sed -n 's/^Y=//p')
      MON=$(xrandr --listmonitors | tail -n +2 | awk -v x="$MX" -v y="$MY" '
        { n=split($3,a,/[\/x+]/); w=a[1]; h=a[2]; dx=a[4]; dy=a[5];
          if (x>=dx && x<dx+w && y>=dy && y<dy+h) { print NR-1; exit } }')
    fi
    [[ -n "${MON:-}" ]] || MON=0
  fi
  LINE=$(xrandr --listmonitors | sed -n "$((MON+2))p")
  [[ -n "$LINE" ]] || { echo "没有 $MON 号屏，先跑 --list" >&2; exit 1; }
  read -r SIZE X Y < <(echo "$LINE" | awk '{print $3}' |
    sed -E 's#^([0-9]+)/[0-9]+x([0-9]+)/[0-9]+\+([0-9-]+)\+([0-9-]+)$#\1x\2 \3 \4#')
  echo "▶ 录制 $(echo "$LINE" | awk '{print $4}')  ${SIZE}  @ (${X},${Y})"
fi

# yuv420p 要求偶数宽高
SIZE=$(echo "$SIZE" | awk -Fx '{print int($1/2)*2 "x" int($2/2)*2}')
DISP="${DISPLAY:-:0}"

# ---------- 2. 编码器 ----------
pick_auto() {
  if command -v nvidia-smi >/dev/null && nvidia-smi -L >/dev/null 2>&1; then echo nvenc; return; fi
  if [[ -e /dev/dri/renderD128 ]]; then echo vaapi; return; fi
  echo x264
}
[[ "$CODEC" == "auto" ]] && CODEC=$(pick_auto)

enc_args() {
  case "$1" in
    nvenc) echo "-c:v h264_nvenc -preset p4 -rc vbr -cq $CRF -b:v 0 -profile:v high" ;;
    vaapi) echo "-vf format=nv12,hwupload -c:v h264_vaapi -qp $CRF" ;;
    x264)  echo "-c:v libx264 -preset veryfast -crf $CRF -profile:v high" ;;
  esac
}

# 按 nvenc → vaapi → x264 顺序尝试，硬件跑不起来就自动退回 CPU
ORDER=("$CODEC")
[[ "$CODEC" != "x264" ]] && ORDER+=(x264)

# ---------- 3. 录 ----------
run() {
  local c=$1
  local args=(-hide_banner -loglevel warning -stats
    -f x11grab -draw_mouse "$CURSOR" -framerate "$FPS" -video_size "$SIZE" -i "${DISP}+${X},${Y}")
  [[ -n "$AUDIO" ]] && args+=(-f pulse -i default)
  # shellcheck disable=SC2206
  args+=($(enc_args "$c") -pix_fmt yuv420p)
  [[ -n "$AUDIO" ]] && args+=(-c:a aac -b:a 192k -shortest)
  [[ "$SECS" != "0" ]] && args+=(-t "$SECS")
  args+=(-movflags +faststart -y "$OUT")

  echo "▶ 输出 $OUT   (${c}, ${FPS}fps, crf ${CRF})"
  [[ "$SECS" == "0" ]] && echo "  按 Ctrl-C 结束（会自动封装好，别 kill -9）"

  ffmpeg "${args[@]}" &
  local pid=$!
  trap 'kill -INT "$pid" 2>/dev/null || true' INT TERM
  wait "$pid" || return 1
}

RC=1
for c in "${ORDER[@]}"; do
  if run "$c"; then RC=0; break; else
    [[ "$c" != "x264" ]] && { echo "⚠ ${c} 不可用，退回 CPU 编码重试…" >&2; rm -f "$OUT"; }
  fi
done

if [[ $RC -eq 0 && -s "$OUT" ]]; then
  ffprobe -v error -show_entries format=duration,size -show_entries stream=width,height,codec_name \
    -of default=nw=1 "$OUT" 2>/dev/null | sed 's/^/  /'
  echo "✔ 完成: $OUT"
else
  echo "✘ 录制失败，看上面的 ffmpeg 报错" >&2; exit 1
fi
