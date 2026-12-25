#!/usr/bin/env python3
"""把 URDF 的原始 STL（全分辨率，不做任何简化）导出为浏览器可加载的紧凑二进制。

输出:
  mockups/urdf-full.bin      二进制: [u32 headerLen][header JSON(4 字节对齐 padding)][每个 mesh: u16 量化顶点, i8 法线, u16/u32 索引]
  mockups/urdf-full.js       window.URDF_FULL_B64 = "base64(...)"   （file:// 下 <script src> 可加载）
  mockups/urdf-full-meta.json 仅 links/joints（给 HTML 内联兜底用）

用法: python3 tools/urdf_export_full.py
"""
import sys, json, base64, struct
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import urdf_bake as ub

ROOT = Path(__file__).resolve().parent.parent
OUT_BIN = ROOT / "mockups/urdf-full.bin"
OUT_JS = ROOT / "mockups/urdf-full.js"
OUT_META = ROOT / "mockups/urdf-full-meta.json"


def main():
    argv = sys.argv[1:]
    src_json = None
    stem = "urdf-full"
    if "--json" in argv:
        src_json = Path(argv[argv.index("--json") + 1])
    if "--out" in argv:
        stem = argv[argv.index("--out") + 1]
    out_bin = ROOT / "mockups" / (stem + ".bin")
    out_js = ROOT / "mockups" / (stem + ".js")
    out_meta = ROOT / "mockups" / (stem + "-meta.json")

    seen = {}
    if src_json:
        d = json.loads(src_json.read_text(encoding="utf-8"))
        links, joints = d["links"], d["joints"]
        for fn, m in d["meshes"].items():
            seen[fn] = (np.array(m["v"]), np.array(m["f"]), np.array(m["n"]) if "n" in m else None)
    else:
        links, joints = ub.parse()
        for lname, vis in links.items():
            for v in vis:
                fn = v["file"]
                if fn not in seen:
                    tri = ub.load_stl(ub.SRC / "meshes" / fn)
                    vv, ff = ub.weld(tri)
                    seen[fn] = (vv, ff, None)

    header = {"links": links, "joints": joints, "meshes": {}}
    chunks = []
    off = 0
    tot_tris = tot_verts = 0

    for fn, (vv, ff, nn0) in seen.items():
        vv = np.asarray(vv, dtype=np.float64)
        ff = np.asarray(ff, dtype=np.int64)
        mn = vv.min(0); mx = vv.max(0)
        rng = np.where(mx > mn, mx - mn, 1.0)
        q = np.round((vv - mn) / rng * 65535.0).clip(0, 65535).astype("<u2")
        nn = nn0 if nn0 is not None else ub.vertex_normals(vv, ff)
        qn = np.round(np.asarray(nn) * 127.0).clip(-127, 127).astype("i1")
        idx16 = len(vv) <= 65535
        fi = ff.reshape(-1).astype("<u2" if idx16 else "<u4")

        pos_b = q.tobytes(); nor_b = qn.tobytes(); idx_b = fi.tobytes()
        opos = off; off += len(pos_b)
        onor = off; off += len(nor_b)
        if off % 4: off += 4 - (off % 4)
        oidx = off; off += len(idx_b)
        if off % 4: off += 4 - (off % 4)
        chunks += [pos_b, nor_b]
        # padding after nor to align idx
        pad = oidx - (onor + len(nor_b))
        if pad: chunks.append(b"\0" * pad)
        chunks.append(idx_b)
        pad2 = off - (oidx + len(idx_b))
        if pad2: chunks.append(b"\0" * pad2)

        header["meshes"][fn] = {
            "n": int(len(vv)), "t": int(len(ff)),
            "min": [float(x) for x in mn], "scale": [float(x) for x in rng / 65535.0],
            "opos": opos, "onor": onor, "oidx": oidx, "i16": bool(idx16),
        }
        tot_verts += len(vv); tot_tris += len(ff)
        print(f"{fn:30} verts={len(vv):7} tris={len(ff):7} i16={idx16}", file=sys.stderr)

    hb = json.dumps(header, separators=(",", ":")).encode("utf-8")
    hl = len(hb)
    pad = (-(hl + 4)) % 4
    hb = hb + b" " * pad
    hl = len(hb)
    blob = struct.pack("<I", hl) + hb + b"".join(chunks)
    out_bin.write_bytes(blob)
    out_js.write_text('window.URDF_FULL_B64="' + base64.b64encode(blob).decode("ascii") + '";', encoding="utf-8")
    out_meta.write_text(json.dumps({"links": links, "joints": joints}, separators=(",", ":")), encoding="utf-8")
    print(f"OK {stem} bins={len(blob)} js={out_js.stat().st_size} verts={tot_verts} tris={tot_tris} header={hl}", file=sys.stderr)


if __name__ == "__main__":
    main()
