#!/usr/bin/env python3
"""本地演示用假后端（只用 Python 标准库，不装任何包）。

- 提供控制后端的 REST 接口（工作流步骤）
- 提供 /ws/v1/status WebSocket，每 0.5 秒推一帧和真机同结构的 status 帧
- 数据全部是模拟值，仅用于大屏演示/截图；不连接任何真实设备

用法:
    python3 tools/mock_backend.py            # 监听 127.0.0.1:8000
    python3 tools/mock_backend.py --port 8000
页面地址加 ?api=127.0.0.1
"""
import argparse
import base64
import hashlib
import json
import math
import socket
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
ROBOT = "robot_001"
FLOW_NAME = "取样制样送样"
FLOW_STEPS = [
    {"id": "step_1", "label": "任务下发"},
    {"id": "step_2", "label": "前往取样位"},
    {"id": "step_3", "label": "双臂取样"},
    {"id": "step_4", "label": "制样"},
    {"id": "step_5", "label": "送样"},
    {"id": "step_6", "label": "成分报告"},
]
STEP_SECONDS = 4.0
START = time.time()


def current_status():
    t = time.time() - START
    idx = 2  # 演示固定停在「双臂取样」
    # 平滑位置轨迹（单位 m / rad）
    x = 3.0 + 0.6 * math.sin(t * 0.18)
    y = 1.5 + 0.35 * math.cos(t * 0.15)
    theta = 0.3 * math.sin(t * 0.12)

    RIGHT_BASE = [0.0, 0.0, 0.0, -70.0, 0.0, 0.0, 0.0]
    LEFT_BASE = [0.0, 0.0, 0.0, 70.0, 0.0, 0.0, 0.0]

    lift_cm = 47.0
    head_pan = 0.0
    head_tilt = 0.0

    def arm(side, sgn):
        base = RIGHT_BASE if side == "right" else LEFT_BASE
        ph = 0.0 if side == "right" else 1.6
        ang = [round(base[k], 2) for k in range(7)]  # 静止姿态，不做摆动
        ee = {
            "x": round(640 + sgn * 40 + 30 * math.sin(t * 0.3), 1),
            "y": round(-210 + 80 * math.sin(t * 0.21), 1),
            "z": round(540 + 60 * math.cos(t * 0.27), 1),
            "roll": 180.0, "pitch": -90.0, "yaw": 0.0,
        }
        return {
            "joint_angles": ang,
            "end_effector": ee,
            "coordinate_frame": "base_link",
            "status": "running" if idx == 2 else "idle",
            "error_code": 0,
        }

    def gripper(width, state):
        return {
            "state": state,
            "claw_status": 7 if state == "grip_ok" else 3,
            "claw_status_text": state,
            "claw_error": 0, "motor_error": 0,
            "current_width_mm": round(width, 1),
            "bus_voltage_v": 24.1,
            "driver_temperature_c": round(38.0 + 2 * math.sin(t * 0.2), 1),
            "online": True, "has_error": False,
        }

    return {
        "position": {"x": round(x, 3), "y": round(y, 3), "theta": round(theta, 3)},
        "current_map": "plant_south",
        "battery": int(round(76 - 2 * math.sin(t * 0.05))),
        "charging": False,
        "mode": "AUTO",
        "lift_height": 0,
        "gripper": {
            "left": gripper(62.0 + 3 * math.sin(t * 0.4), "ready"),
            "right": gripper(48.5 + 4 * math.sin(t * 0.5), "grip_ok"),
        },
        "enabled": True,
        "error_code": 0,
        "task_status": "running",
        "execution": {
            "execution_id": "exec_mock_001",
            "workflow_name": FLOW_NAME,
            "state": "running",
            "current_step_index": idx,
            "total_steps": len(FLOW_STEPS),
            "message": FLOW_STEPS[idx]["label"],
            "command_id": "cmd_mock_001",
        },
        "arm": {"left": arm("left", 1), "right": arm("right", -1)},
        "motor": {
            "head_pan_deg": round(head_pan, 2),
            "head_tilt_deg": round(head_tilt, 2),
            "lift_height_cm": round(lift_cm, 2),
        },
        "source_status": {
            "chassis": True, "ros2_status": True,
            "ros2_motor": True, "ros2_joint": True,
        },
        "chassis_error": None,
        "chassis_state": "running",
        "upper_body_connected": True,
        "disk_free_gb": 120.5,
        "disk_low": False,
        "cpu_percent": round(31.0 + 6 * math.sin(t * 0.3), 1),
        "mem_percent": 52.0,
        "mem_used_gb": 8.3,
        "mem_total_gb": 16.0,
        "temp_c": round(56.0 + 2 * math.sin(t * 0.2), 1),
    }


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def _send_json(self, status, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/ws/v1/status" or (self.headers.get("Upgrade", "").lower() == "websocket"):
            self._handle_ws()
            return
        if path == "/api/v1/robot/%s/workflows/executions/current" % ROBOT:
            st = current_status()
            self._send_json(200, {"code": 0, "message": "ok", "data": st["execution"]})
        elif path.startswith("/api/v1/robot/%s/workflows/" % ROBOT):
            name = urllib.parse.unquote(path.rsplit("/", 1)[1])
            steps = FLOW_STEPS if name == FLOW_NAME else []
            self._send_json(200, {"code": 0, "message": "ok",
                                  "data": {"name": name, "steps": steps}})
        elif path == "/api/v1/robot/%s/workflows" % ROBOT:
            self._send_json(200, {"code": 0, "message": "ok",
                                  "data": {"name": FLOW_NAME, "steps": FLOW_STEPS}})
        else:
            self._send_json(404, {"code": 404, "message": "not found", "data": None})

    def do_POST(self):
        self._send_json(404, {"code": 404, "message": "mock: POST not supported", "data": None})

    def _handle_ws(self):
        key = self.headers.get("Sec-WebSocket-Key")
        if not key:
            self.send_error(400)
            return
        accept = base64.b64encode(
            hashlib.sha1((key + GUID).encode()).digest()).decode()
        self.wfile.write((
            "HTTP/1.1 101 Switching Protocols\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            "Sec-WebSocket-Accept: %s\r\n\r\n" % accept
        ).encode())
        self.wfile.flush()
        self.close_connection = True

        sock = self.connection
        sock.settimeout(0.5)
        stop = threading.Event()

        def reader():
            try:
                while not stop.is_set():
                    try:
                        data = sock.recv(4096)
                    except socket.timeout:
                        continue
                    except OSError:
                        break
                    if not data:
                        break
                    if data and (data[0] & 0x0F) == 8:
                        break
            finally:
                stop.set()

        threading.Thread(target=reader, daemon=True).start()
        try:
            while not stop.is_set():
                payload = json.dumps({
                    "type": "status",
                    "robot_id": ROBOT,
                    "timestamp": int(time.time() * 1000),
                    "payload": current_status(),
                }, ensure_ascii=False).encode("utf-8")
                frame = bytearray([0x81])
                n = len(payload)
                if n < 126:
                    frame.append(n)
                elif n < 65536:
                    frame.append(126)
                    frame += n.to_bytes(2, "big")
                else:
                    frame.append(127)
                    frame += n.to_bytes(8, "big")
                frame += payload
                sock.sendall(bytes(frame))
                time.sleep(0.5)
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        finally:
            stop.set()
            try:
                sock.close()
            except OSError:
                pass


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class WsServer(Server):
    def finish_request(self, request, client_address):
        self.RequestHandlerClass(request, client_address, self)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--host", default="127.0.0.1")
    args = ap.parse_args()

    api = ThreadingHTTPServer((args.host, args.port), Handler)
    api.daemon_threads = True
    threading.Thread(target=api.serve_forever, daemon=True).start()

    print("mock backend on http://%s:%d  (WS: ws://%s:%d/ws/v1/status)"
          % (args.host, args.port, args.host, args.port), flush=True)
    api.serve_forever()


if __name__ == "__main__":
    main()
