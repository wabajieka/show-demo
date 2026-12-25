# 智能取样制样送样系统 · 大屏演示部署包（Ubuntu 22.04 x86_64）

本包是**离线包**：目标机不需要联网、不需要下载任何东西、不需要 root（安装浏览器除外）。

## 内容

```
show-demo/
├── app/
│   ├── main-screen-v2.html     大屏页面（65KB，单文件）
│   ├── urdf-full.js            全分辨率机器人模型（198 万三角面，38MB）
│   └── urdf-mid.js             中档模型（17.6 万面，无独显时自动切换）
├── bin/
│   └── go2rtc                  RTSP → WebRTC 网关（静态二进制，免安装）
├── extras/
│   └── google-chrome-stable_current_amd64.deb   离线 Chrome 安装包（可选）
├── config.env                  机器人 IP / go2rtc 地址 / LOD 设置
├── go2rtc.yaml                 go2rtc 配置（setup.sh 会重新生成）
├── setup.sh                    配置机器人 IP、开机自启
├── start.sh                    一键启动（go2rtc + 全屏浏览器）
├── stop.sh                     停止 go2rtc
├── preflight.sh                部署前自检
├── install-chrome-offline.sh   离线安装 Chrome（仅无浏览器时用）
└── README.md
```

## 依赖

- Ubuntu 22.04 x86_64，图形桌面（X11/Wayland）
- 一个浏览器：Chrome / Chromium / Edge / Firefox 任一即可
- 如果目标机没有浏览器：用 `extras/` 里的 Chrome 离线包，执行 `./install-chrome-offline.sh`（需要 sudo，且系统库齐全）

不需要：Node、npm、Python、Nginx、数据库、外网。

## 部署步骤

1. 解压到**路径不含空格**的目录（例如 `~/show-demo`）：
   ```bash
   tar xzf show-demo-ubuntu22.04-amd64.tar.gz -C ~
   cd ~/show-demo
   ```
2. 自检（只读，不联网）：
   ```bash
   ./preflight.sh
   ```
3. 配置机器人 IP（默认 192.168.0.127，不用改可跳过）：
   ```bash
   ./setup.sh --robot-ip 192.168.0.127
   ```
4. 启动：
   ```bash
   ./start.sh
   ```
   会自动在后台起 go2rtc、用浏览器全屏打开大屏页面。
5. 停止 go2rtc：
   ```bash
   ./stop.sh
   ```

## 常用配置

- 浏览器和 go2rtc **在同一台机**：默认即可（`GO2RTC_HOST=127.0.0.1`、`BIND_IP=127.0.0.1`）。
- 浏览器在**另一台机器**，go2rtc 跑在这台服务器：
  ```bash
  ./setup.sh --robot-ip 192.168.0.127 --bind 0.0.0.0 --go2rtc-host <这台服务器的IP>
  ```
  然后另一台机器的浏览器打开：
  `file://<路径>/app/main-screen-v2.html?api=192.168.0.127&go2rtc=<服务器IP>`
  （需要带 app 目录，且服务器防火墙放行 1984/tcp 和 8555/udp+tcp）
- 强制模型档位：`./setup.sh --lod full` 或 `--lod mid`，留空 = 自动（低于 10fps 自动切 mid）。
- 开机自启：
  ```bash
  ./setup.sh --autostart
  ```
  会写入 `~/.config/autostart/show-demo.desktop`，登录后自动启动大屏；同时生成 `show-demo.desktop` 可复制到桌面。

## 运行逻辑

- `start.sh` 启动 `go2rtc`（配置里的 `streams.monitor` 指向机器人 RTSP），用 `?api=<ROBOT_IP>&go2rtc=<GO2RTC_HOST>` 打开页面。
- 页面数据：`ws://<ROBOT_IP>:8000/ws/v1/status` 实时状态 + REST 读当前流程与步骤。
- 机器人后端或 RTSP 不可达时，页面显示离线/`—`/`NO SIG`，不会显示假数据；孪生仍可演示（标注「演示姿态」）。
- 模型：默认全分辨率；HUD 右上角显示 `URDF · FULL` / `URDF · MID`。

## 故障排查

- go2rtc 日志：`go2rtc.log`；抓包/日志里如出现 `dial tcp ... timeout` 说明机器人 RTSP 不可达。
- 视频不显示：先 `./preflight.sh` 看 8554 是否可达；页面右上角应显示 `LIVE`，中栏左上角为 `CAM-01`。
- 页面卡顿：确认浏览器硬件加速（chrome://gpu），HUD 里看 FPS 与 `URDF · FULL/MID`。
- 通信端口：go2rtc API 1984/tcp；WebRTC 8555/udp+tcp；机器人后端 8000/tcp；RTSP 8554/tcp。
