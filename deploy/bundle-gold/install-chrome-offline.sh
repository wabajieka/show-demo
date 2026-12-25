#!/usr/bin/env bash
# 离线安装 Chrome（仅在目标机没有任何浏览器时使用）
# 安装包在 extras/google-chrome-stable_current_amd64.deb，全部本地完成。
# 注意：Chrome 的 deb 依赖系统库；若系统缺依赖，dpkg 会报错并列出缺的包。
set -euo pipefail
HERE="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
cd "$HERE"

if command -v google-chrome >/dev/null 2>&1; then
  echo "系统已有 Chrome：$(command -v google-chrome)"
  exit 0
fi

DEB="$(ls "$HERE"/extras/google-chrome-stable_current_amd64.deb 2>/dev/null | head -1 || true)"
if [ -z "$DEB" ]; then
  echo "没有找到 extras/google-chrome-stable_current_amd64.deb" >&2
  exit 1
fi

echo "检查依赖..."
MISSING=""
while IFS= read -r dep; do
  [ -z "$dep" ] && continue
  # 对 "a | b" 这类备选依赖，任一满足即可
  found=0
  IFS='|' read -ra alts <<< "$dep"
  for alt in "${alts[@]}"; do
    name="$(echo "$alt" | sed 's/(.*//; s/^ *//; s/ *$//')"
    [ -z "$name" ] && continue
    if dpkg -s "$name" >/dev/null 2>&1 || dpkg-query -W -f='${Status}' "$name" 2>/dev/null | grep -q "install ok installed"; then
      found=1; break
    fi
  done
  [ "$found" = "1" ] || MISSING="$MISSING $dep"
done < <(dpkg-deb -f "$DEB" Depends | tr ',' '\n')

if [ -n "$MISSING" ]; then
  echo "缺少依赖：" >&2
  echo "$MISSING" >&2
  echo "请先把缺失依赖的 .deb 放到一起，或用同版本系统镜像离线安装；否则请用系统已有的 Chromium/Firefox。" >&2
  exit 1
fi

sudo dpkg -i "$DEB"
echo "Chrome 安装完成：$(command -v google-chrome || true)"
