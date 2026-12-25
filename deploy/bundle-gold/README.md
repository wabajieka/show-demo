# 智能取样制样送样系统 · 黑金典藏版大屏部署包（Ubuntu 22.04 x86_64）

本包是**离线包**：目标机全程不联网、不下载任何东西、不需要 root（安装浏览器除外）、不需要任何 Python 包。
本包只部署 **黑金典藏版**（`main-screen-v3-gold.html`）。

## 内容

```
show-demo-gold/
├── app/
│   ├── main-screen-v3-gold.html   黑金典藏版大屏页面（单文件）
│   ├── urdf-full.js               全分辨率机器人模型（198 万三角面，38MB）
│   ├── urdf-mid.js                中档模型（17.6 万面，无独显时自动切换）
│   └── logos/                     宝武 / 宝信 / 图灵 LOGO
├── bin/
│   └── go2rtc                     RTSP → WebRTC 网关（静态二进制，免安装）
├── extras/
│   ├── google-chrome-stable_current_amd64.deb   离线 Chrome 安装包（可选）
│   └── nomachine_9.8.2-1_amd64.deb              NoMachine 免费服务器版（可选）
├── config.env                     机器人 IP / go2rtc 地址 / LOD 设置
├── go2rtc.yaml                    go2rtc 配置（setup.sh 会重新生成）
├── 一键部署.sh                    一条命令完成配置 + 启动网关 + 登录自启
├── setup.sh                       只改配置 / 自启（可重复执行）
├── start.sh                       启动（go2rtc + 全屏浏览器；--no-browser / --browser-only）
├── stop.sh                        停止 go2rtc
├── preflight.sh                   部署前自检（只读）
├── install-chrome-offline.sh      离线安装 Chrome（仅无浏览器时用）
└── README.md
```

## 依赖

- Ubuntu 22.04 x86_64，图形桌面（X11/Wayland）
- 一个浏览器：Chrome / Chromium / Edge / Firefox 任一即可（没有就用 extras 里的 Chrome 离线装）
- 不需要：Node、npm、Python、Nginx、数据库、外网

## 一条命令部署（SSH 也可以）

```bash
tar xzf show-demo-gold-ubuntu22.04-amd64.tar.gz -C ~
cd ~/show-demo-gold
./一键部署.sh
```

脚本会完成：检查文件与浏览器（缺浏览器先离线装 Chrome）→ 写入机器人 IP 配置 → 后台启动 go2rtc
→ 写入登录自启（登录桌面后自动全屏打开黑金版）→ 如果当前有图形会话会立刻全屏打开页面。

常用参数：

```bash
./一键部署.sh --robot-ip 192.168.0.127 --lod full   # 指定机器人 IP、强制全分辨率
./一键部署.sh --no-browser                          # SSH 场景，只部署不开浏览器
./一键部署.sh --no-autostart                        # 不写登录自启
```

部署后核对：

```bash
curl -s http://127.0.0.1:1984/api/streams      # 应看到 monitor / rtsp://<ROBOT_IP>:8554/monitor
./preflight.sh                                  # 只读自检（文件 / 浏览器 / 网络 / 端口）
```

## SSH + NoMachine 看画面

本服务器通常没有接显示器，只能在 NoMachine 建立的图形桌面里看大屏：

1. 在服务器上安装 NoMachine 免费服务器版 9.8.2（Ubuntu 22.04 x86_64）：

   ```bash
   sudo dpkg -i extras/nomachine_9.8.2-1_amd64.deb
   # 若缺依赖：sudo apt-get install -f   （但请尽量离线，包内 deb 本身已包含主要依赖）
   ```

   免费版说明：NoMachine v10 起官方已取消免费版；**9.8.2 是最后一个免费服务器版**，支持 Ubuntu 8.04–26.04。
   包 SHA256：`6c26d79ccfd21aca8a2d72b01b291896e8909adcb173eeabc75d8fdc59b83b64`。
   若服务器没装桌面环境，NoMachine 连上去也不会有可视桌面，需要先有 XFCE/GNOME 等桌面（离线包不包含）。
   Ubuntu 22.04 默认会话在 Wayland 下可能无法被 NoMachine 捕获，请使用 Xorg 会话（登录界面选 "Ubuntu on Xorg"；
   或 `/etc/gdm3/custom.conf` 里设 `WaylandEnable=false`）。

2. 本机装 NoMachine 客户端（同版本 9.8.2 客户端即可），新建连接：主机填服务器 IP，端口默认 4000，用服务器用户名密码登录。

3. 登录服务器桌面后：
   - `一键部署.sh` 已写入登录自启，正常情况下会自动全屏打开黑金版页面；
   - 若没自动打开，在桌面里打开终端执行：

     ```bash
     ~/show-demo-gold/start.sh --browser-only
     ```

   - 只需画面、不想每次手动开时，确认 `~/.config/autostart/show-demo.desktop` 存在即可。

## 常用配置

- 浏览器和 go2rtc 在同一台机（默认）：`GO2RTC_HOST=127.0.0.1`、`BIND_IP=127.0.0.1`。
- 浏览器在另一台机器：

  ```bash
  ./setup.sh --robot-ip 192.168.0.127 --bind 0.0.0.0 --go2rtc-host <这台服务器的IP>
  ```

  另一台机器浏览器打开 `file://<路径>/app/main-screen-v3-gold.html?api=192.168.0.127&go2rtc=<服务器IP>`
  （需带上 app 目录与 urdf-*.js；服务器放行 1984/tcp 和 8555/udp+tcp）。
- 模型档位：`./setup.sh --lod full|mid`，留空 = 自动（连续低帧率自动切 mid）。
- 自启：`./setup.sh --autostart` 写入 `~/.config/autostart/show-demo.desktop`，并生成 `show-demo.desktop` 可复制到桌面。

## 运行逻辑

- `start.sh` 启动 `go2rtc`，全屏打开 `app/main-screen-v3-gold.html?api=<ROBOT_IP>&go2rtc=<GO2RTC_HOST>`。
- 页面数据：`ws://<ROBOT_IP>:8000/ws/v1/status` 实时状态 + REST 读当前流程与步骤（Chrome 加了 `--disable-web-security` 以读无 CORS 的后端）。
- 页面视觉：黑金沉浸影厅布局（视频满屏铺底、两侧暗金毛玻璃悬浮卡片、悬浮步骤条），见 `mockups/themes.html` 对比页。
- 机器人后端或 RTSP 不可达时，页面显示离线/`—`/`NO SIG`，不会显示假数据；孪生仍可演示（标注「演示姿态」）。
- 模型：默认全分辨率；HUD 右上角显示 `URDF · FULL` / `URDF · MID`。

## 故障排查

- go2rtc 日志：`go2rtc.log`；出现 `dial tcp ... timeout` 说明机器人 RTSP 不可达。
- 视频不显示：`./preflight.sh` 看 8554 是否可达；页面右上角应为 `LIVE`，中栏左上角为 `CAM-01`。
- 看画面全部是黑 / 没有图形会话：确认 `echo $DISPLAY` 非空，说明要在 NoMachine 桌面里运行 `start.sh --browser-only`。
- 页面卡顿：确认浏览器硬件加速（chrome://gpu），HUD 看 FPS 与 `URDF · FULL/MID`。
- 端口：go2rtc API 1984/tcp；WebRTC 8555/udp+tcp；机器人后端 8000/tcp；RTSP 8554/tcp；NoMachine 4000/tcp。
- 停止：`./stop.sh`（只停 go2rtc；浏览器直接关闭窗口）。
