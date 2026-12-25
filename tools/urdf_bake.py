#!/usr/bin/env python3
"""把真实 URDF 烘焙成前端可用的紧凑 JSON。

- 解析 URDF 的 link / joint（每根关节的 parent、child、origin、axis、limit）
- 读取 visual 里的 mesh（binary STL），焊接顶点后用 QEM (fast_simplification) 抽稀
- 计算平滑顶点法线（面积加权），供前端做平滑光照
- 只保留 mesh visual（原 URDF 里 base_link 那几块红色碰撞外壳和 3x3 地面垫片丢弃）
- 输出给 mockups/main-screen-v2.html 内联用的数据块

用法: python3 tools/urdf_bake.py [--budget 30000] [--max-tris 300] [--out mockups/urdf-data.json]
"""
import argparse, json, math, struct, sys, xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np

try:
    from fast_simplification import simplify as qem_simplify
except Exception:
    qem_simplify = None

SRC = Path("/home/dw/ros2_workspace/kty-project/furance_robot-main/ros2_ws/src/t1_robot/t1_description")
URDF = SRC / "urdf/t1.urdf"

STL_DTYPE = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])

def load_stl(path):
    with open(path, "rb") as f:
        f.read(80)
        n = struct.unpack("<I", f.read(4))[0]
        data = np.frombuffer(f.read(n * 50), dtype=STL_DTYPE)
    return data["v"].astype(np.float64)

def rpy_matrix(r, p, y):
    cr, sr = math.cos(r), math.sin(r)
    cp, sp = math.cos(p), math.sin(p)
    cy, sy = math.cos(y), math.sin(y)
    return np.array([
        [cy*cp, cy*sp*sr - sy*cr, cy*sp*cr + sy*sr],
        [sy*cp, sy*sp*sr + cy*cr, sy*sp*cr - cy*sr],
        [-sp,   cp*sr,            cp*cr],
    ])

def weld(tri):
    """STL 三角汤 → 索引网格（顶点按 0.1mm 焊接）。"""
    v = tri.reshape(-1, 3)
    key = np.round(v, 4).astype(np.float32)
    uniq, inv = np.unique(key, axis=0, return_inverse=True)
    faces = inv.reshape(-1, 3)
    keep = (faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])
    faces = faces[keep]
    if len(faces):
        fs = np.sort(faces, axis=1)
        _, idx = np.unique(fs, axis=0, return_index=True)
        faces = faces[np.sort(idx)]
    return uniq.astype(np.float64), faces.astype(np.int64)

def cluster_mesh(v, faces, cells, nn=None):
    """顶点聚类抽稀；给了法线就按法线方向分桶，避免薄壁两侧被并到一起。"""
    mn, mx = v.min(0), v.max(0)
    span = max((mx - mn).max(), 1e-9)
    step = span / cells
    grid = np.floor((v - mn) / step).astype(np.int64)
    if nn is not None:
        ax = np.abs(nn).argmax(1)
        sg = (nn[np.arange(len(nn)), ax] < 0).astype(np.int64)
        grid = np.concatenate([grid, (ax * 2 + sg)[:, None]], axis=1)
    uniq, inv = np.unique(grid, axis=0, return_inverse=True)
    k = len(uniq)
    sums = np.zeros((k, 3)); cnt = np.zeros(k)
    np.add.at(sums, inv, v); np.add.at(cnt, inv, 1.0)
    nv = sums / cnt[:, None]
    f2 = inv[faces]
    keep = (f2[:, 0] != f2[:, 1]) & (f2[:, 1] != f2[:, 2]) & (f2[:, 0] != f2[:, 2])
    f2 = f2[keep]
    if len(f2) == 0:
        return np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64)
    fs = np.sort(f2, axis=1)
    _, idx = np.unique(fs, axis=0, return_index=True)
    return nv, f2[np.sort(idx)]


def cluster(tri, cells):
    v, f = weld(tri)
    return cluster_mesh(v, f, cells)

def vertex_normals(v, f):
    """面积加权平滑法线。"""
    tri = v[f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    vn = np.zeros_like(v)
    for k in range(3):
        np.add.at(vn, f[:, k], n)
    ln = np.linalg.norm(vn, axis=1, keepdims=True)
    ln[ln < 1e-12] = 1.0
    return vn / ln

def decimate(tri, target):
    """返回 (verts, faces, normals)。优先 QEM，失败则分簇。"""
    v, f = weld(tri)
    if len(f) == 0:
        return np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64), np.zeros((0, 3))
    if len(f) > target and qem_simplify is not None:
        try:
            red = max(0.0, 1.0 - target / len(f))
            v2, f2 = qem_simplify(v, f, target_count=int(target), agg=10.0)
            v2 = np.asarray(v2, dtype=np.float64); f2 = np.asarray(f2, dtype=np.int64)
            # 清掉退化三角形
            keep = (f2[:, 0] != f2[:, 1]) & (f2[:, 1] != f2[:, 2]) & (f2[:, 0] != f2[:, 2])
            f2 = f2[keep]
            if len(f2) > 0:
                return v2, f2, vertex_normals(v2, f2)
        except Exception as e:
            print("qem failed, fallback:", e, file=sys.stderr)
    if len(f) > target:
        lo, hi = 4, 120
        best = None
        for _ in range(12):
            c = (lo + hi) / 2
            nv, f2 = cluster(tri, c)
            n = len(f2)
            if n > target: hi = c
            else: lo = c
            if best is None or abs(n - target) < abs(len(best[2]) - target):
                best = (c, nv, f2)
        nv, f2 = best[1], best[2]
        return nv, f2, vertex_normals(nv, f2)
    return v, f, vertex_normals(v, f)


def cluster_to(tri, target):
    v, f = weld(tri)
    nn = vertex_normals(v, f)
    lo, hi = 2, 200
    best = None
    for _ in range(14):
        c = (lo + hi) / 2
        nv, f2 = cluster_mesh(v, f, c, nn)
        n = len(f2)
        if n > target: hi = c
        else: lo = c
        if best is None or abs(n - target) < abs(len(best[2]) - target):
            best = (c, nv, f2)
    return best[1], best[2]

def parse():
    root = ET.parse(URDF).getroot()
    links = {}
    for l in root.findall("link"):
        vis = []
        for v in l.findall("visual"):
            g = v.find("geometry")
            if g is None or len(g) == 0:
                continue
            c = list(g)[0]
            if c.tag != "mesh":
                continue  # 外壳碰撞块 / 地面垫片，丢掉
            raw = c.get("filename", "")
            fn = raw.split("meshes/", 1)[1] if "meshes/" in raw else raw.split("/")[-1]
            scale = [float(x) for x in (c.get("scale") or "1 1 1").split()]
            o = v.find("origin")
            xyz = [float(x) for x in (o.get("xyz") if o is not None else "0 0 0").split()]
            rpy = [float(x) for x in (o.get("rpy") if o is not None else "0 0 0").split()]
            vis.append({"file": fn, "xyz": xyz, "rpy": rpy, "scale": scale})
        if vis:
            links[l.get("name")] = vis
    joints = []
    for j in root.findall("joint"):
        o = j.find("origin")
        ax = j.find("axis")
        lim = j.find("limit")
        joints.append({
            "name": j.get("name"),
            "type": j.get("type"),
            "parent": j.find("parent").get("link"),
            "child": j.find("child").get("link"),
            "xyz": [float(x) for x in (o.get("xyz") if o is not None else "0 0 0").split()],
            "rpy": [float(x) for x in (o.get("rpy") if o is not None else "0 0 0").split()],
            "axis": [float(x) for x in (ax.get("xyz") if ax is not None else "1 0 0").split()],
            "lower": float(lim.get("lower")) if lim is not None and lim.get("lower") is not None else None,
            "upper": float(lim.get("upper")) if lim is not None and lim.get("upper") is not None else None,
        })
    return links, joints

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget", type=int, default=30000, help="总三角面预算")
    ap.add_argument("--max-tris", type=int, default=300, help="当不使用预算分配时的每 mesh 上限")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "mockups/urdf-data.json"))
    ap.add_argument("--floor", action="store_true", help="只做 QEM 到库的能力下限（不叠加顶点聚类），保留小件原始网格")
    args = ap.parse_args()

    links, joints = parse()
    # 先读所有 STL 拿原始面数，按面数占比分配预算（小 mesh 保底 120 面，单 mesh 封顶 4000）
    meshes = {}
    raw_counts = {}
    for lname, vis in links.items():
        for v in vis:
            fn = v["file"]
            if fn in raw_counts:
                continue
            tri = load_stl(SRC / "meshes" / fn)
            vv, ff = weld(tri)
            raw_counts[fn] = len(ff)
            meshes[fn] = (tri, vv, ff)
    total_raw = sum(raw_counts.values())
    print(f"raw tris: {total_raw}, meshes: {len(raw_counts)}", file=sys.stderr)

    out_meshes = {}
    total = 0
    for fn, (tri, vv, ff) in meshes.items():
        n = raw_counts[fn]
        if args.floor:
            target = 4 if n >= 3000 else n
        elif args.budget:
            target = int(round(args.budget * n / total_raw))
            target = max(120, min(4000, target))
        else:
            target = args.max_tris
        target = min(target, n)
        if target < n:
            # 直接用已焊接的网格简化
            if qem_simplify is not None:
                red = max(0.0, 1.0 - target / n)
                v2, f2 = qem_simplify(vv.astype(np.float32), ff.astype(np.int32), target_count=int(target), agg=10.0)
                v2 = np.asarray(v2, dtype=np.float64); f2 = np.asarray(f2, dtype=np.int64)
                keep = (f2[:, 0] != f2[:, 1]) & (f2[:, 1] != f2[:, 2]) & (f2[:, 0] != f2[:, 2])
                f2 = f2[keep]
                if len(f2) > target * 1.5 and not args.floor:
                    # QEM 触底（非流形/细碎特征），再叠一层顶点聚类压到预算内
                    nv2, f3 = cluster_to(v2[f2], target)
                    v2, f2 = nv2, f3
                nv, nf, nn = v2, f2, vertex_normals(v2, f2)
            else:
                nv, nf, nn = decimate(tri, target)
        else:
            nv, nf, nn = vv, ff, vertex_normals(vv, ff)
        out_meshes[fn] = {
            "v": [[round(float(x), 4) for x in row] for row in nv],
            "n": [[round(float(x), 3) for x in row] for row in nn],
            "f": nf.tolist(),
        }
        total += len(nf)
        print(f"{fn:28} raw={n:7} -> {len(nf):5} verts={len(nv)}", file=sys.stderr)

    out = {"links": {k: v for k, v in links.items()}, "joints": joints, "meshes": out_meshes}
    Path(args.out).write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    print(f"meshes={len(out_meshes)} total_tris={total} bytes={Path(args.out).stat().st_size}", file=sys.stderr)

if __name__ == "__main__":
    main()
