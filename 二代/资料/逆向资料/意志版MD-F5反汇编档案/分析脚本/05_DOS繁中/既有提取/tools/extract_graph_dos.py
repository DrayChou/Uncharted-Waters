#!/usr/bin/env python3
"""提取 DOS 版《大航海时代2》(sea2) GRAPH.DAT / GRAPH2.DAT / ENDGRP.DAT 图像.

解码算法移植自 uncharted-waters-2-research (TypeScript):
  scripts/art/graph-format.ts  (RLE + 4bpp planar, WORD_STRIDE=160)
  scripts/ships/graph-ships.ts (GRAPH 记录 28..52 = 25 船图, 船 ID 序)

输出:
  art_dos/graph/graph_NNN_WxH.png      全部图像记录
  art_dos/ships/ship_NN_<船名>.png     25 船图 (中文船名来自 main_exe_tables.json)
  art_dos/ships/ships_sheet.png        25 船横向拼合 (船 ID 序)
"""
import io
import json
import struct
import sys
from pathlib import Path

from PIL import Image

SEA2 = Path(r"E:/Games/大航海时代2/sea2")
OUT = Path(__file__).resolve().parent.parent / "art_dos"

WORD_STRIDE = 160

# UW2 DOSBox palette (16 色 VGA)
PALETTE = [
    (0, 0, 0), (0, 65, 211), (211, 65, 0), (243, 65, 195),
    (0, 162, 97), (0, 162, 243), (243, 162, 0), (243, 227, 211),
    (113, 113, 146), (162, 162, 195), (211, 113, 65), (0, 97, 195),
    (0, 97, 97), (113, 81, 97), (162, 113, 81), (0, 65, 178),
]


def read_graph_records(data: bytes):
    """GRAPH 容器: 首部 u32BE = 偏移表字节数; 表内 u32BE 递增; 返回记录列表."""
    if len(data) < 4:
        return None
    first = struct.unpack_from(">I", data, 0)[0]
    if first < 4 or first > len(data) or first % 4:
        return None
    n = first // 4
    offs = list(struct.unpack_from(f">{n}I", data, 0))
    if offs[0] != first:
        return None
    if any(o < first or o > len(data) for o in offs):
        return None
    if any(offs[i] >= offs[i + 1] for i in range(n - 1)):
        return None
    offs.append(len(data))
    return [data[offs[i]:offs[i + 1]] for i in range(n)]


def _table_value(rec: bytes, pos: int, cmd: int, table):
    count = (cmd & 0x07) + 1
    mode = cmd & 0x78
    if mode == 0:
        return 0, count, pos
    if cmd & 0x40:
        return table[(mode >> 3) & 0x07], count, pos
    if mode == 0x38:
        if pos + 1 >= len(rec):
            raise ValueError("record ended inside literal word")
        return rec[pos + 1] | (rec[pos] << 8), count, pos + 2
    case = ((mode - 0x08) >> 2) // 2
    if pos >= len(rec):
        raise ValueError("record ended inside literal byte")
    b = rec[pos]
    if case == 0:
        v = b
    elif case == 1:
        v = (b & 0x0F) | ((b & 0xF0) << 4)
    elif case == 2:
        v = (b & 0x0F) | ((b & 0xF0) << 8)
    elif case == 3:
        v = (b << 4) & 0xFFFF
    elif case == 4:
        v = ((b & 0x0F) << 4) | ((b & 0xF0) << 8)
    elif case == 5:
        v = (b << 8) & 0xFFFF
    else:
        raise ValueError(f"unsupported low-command case {case}")
    return v, count, pos + 1


def _decode_words(rec: bytes):
    """RLE 解码出像素字; 返回 (w, h, words, pos). payload 中途结束则报错."""
    if len(rec) < 20:
        raise ValueError("record too short")
    w, h = struct.unpack_from("<HH", rec, 0)
    table = list(struct.unpack_from("<8H", rec, 4))
    pos = 20
    units_per_row = (w + 3) // 4
    words = [0] * (WORD_STRIDE * h + units_per_row + 8)
    for row in range(h):
        out = row * WORD_STRIDE
        remaining = units_per_row
        while remaining > 0:
            if pos >= len(rec):
                raise ValueError(f"row {row}: payload ended")
            cmd = rec[pos]
            pos += 1
            if cmd & 0x80:
                count = (cmd & 0x0F) + 1
                dist = ((cmd >> 4) & 0x03) + 1
                src = out - (dist * WORD_STRIDE if (cmd & 0x40) else dist)
                for _ in range(count):
                    words[out] = words[src] if src >= 0 else 0
                    out += 1
                    src += 1
                remaining -= count
            else:
                v, count, pos = _table_value(rec, pos, cmd, table)
                for _ in range(count):
                    words[out] = v
                    out += 1
                remaining -= count
    return w, h, words, pos


def _words_to_image(w: int, h: int, words):
    """words (4bpp planar) -> RGB Image (经 frombytes 缓冲区构建)."""
    units_per_row = (w + 3) // 4
    buf = bytearray(w * h * 3)
    pixel = 0
    for row in range(h):
        for g in range(units_per_row):
            word = words[row * WORD_STRIDE + g]
            masks = [word & 0xF, (word >> 4) & 0xF, (word >> 8) & 0xF, (word >> 12) & 0xF]
            for sb in (3, 2, 1, 0):
                ci = 0
                for plane in range(4):
                    ci |= ((masks[plane] >> sb) & 1) << plane
                if pixel < w * h:
                    r, g, b = PALETTE[ci]
                    buf[pixel * 3] = r
                    buf[pixel * 3 + 1] = g
                    buf[pixel * 3 + 2] = b
                    pixel += 1
    return Image.frombytes("RGB", (w, h), bytes(buf))


def decode_graph_record(rec: bytes):
    """返回 (width, height, Image). 记录头: u16LE w, u16LE h, 8×u16LE 表.

    严格模式: 要求 payload 恰好消耗完 (pos == len(rec))."""
    w, h, words, pos = _decode_words(rec)
    if pos != len(rec):
        raise ValueError(f"decoded {pos} of {len(rec)} bytes")
    return w, h, _words_to_image(w, h, words)


def decode_graph_record_lenient(rec: bytes):
    """宽松模式: 解码声明的 h 行, 忽略尾部多余字节.

    返回 (w, h, Image, trailing). 用于 6 条「声明尺寸内 RLE 完整、
    但记录尾部有未消耗字节」的记录 (GRAPH.DAT #0/#2/#3/#62 等).
    尾部字节来源未明, 图像按声明尺寸渲染."""
    w, h, words, pos = _decode_words(rec)
    trailing = len(rec) - pos
    return w, h, _words_to_image(w, h, words), trailing


def ship_names():
    """二代 25 船中文名 (MAIN.EXE 内嵌表, id 0..24)."""
    p = Path(__file__).resolve().parent.parent / "tables" / "main_exe_tables.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    return {s["id"]: s["name"] for s in d["ships"]}


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    names = ship_names()
    n_ship = n_img = n_tr = 0
    for fn in ("GRAPH.DAT", "GRAPH2.DAT", "ENDGRP.DAT"):
        p = SEA2 / fn
        if not p.exists():
            print(f"[skip] {fn} 不存在")
            continue
        recs = read_graph_records(p.read_bytes())
        if recs is None:
            print(f"[skip] {fn} 不是 GRAPH 偏移表容器")
            continue
        gdir = OUT / "graph" / fn.split(".")[0].lower()
        gdir.mkdir(parents=True, exist_ok=True)
        ok = 0
        for i, rec in enumerate(recs):
            if len(rec) < 24:
                continue
            try:
                w, h, im = decode_graph_record(rec)
            except Exception as e:
                # 宽松回退: 声明尺寸内 RLE 完整、但记录尾部有未消耗字节
                # (如 GRAPH.DAT #0/#2/#3/#62、GRAPH2.DAT #0、ENDGRP.DAT #58)
                try:
                    w, h, im, trailing = decode_graph_record_lenient(rec)
                except Exception:
                    print(f"  [{fn} #{i}] 解码失败: {e}")
                    continue
                if w < 8 or h < 8:
                    continue
                im.save(gdir / f"{fn.split('.')[0].lower()}_{i:03d}_{w}x{h}_tr.png")
                n_tr += 1
                print(f"  [{fn} #{i}] 宽松恢复 {w}x{h} (尾部 {trailing}B 未消耗) → _tr.png")
                continue
            if w < 8 or h < 8:
                continue
            im.save(gdir / f"{fn.split('.')[0].lower()}_{i:03d}_{w}x{h}.png")
            ok += 1
            # 船图: GRAPH.DAT 记录 28..52 = 船 ID 0..24
            if fn == "GRAPH.DAT" and 28 <= i <= 52:
                sid = i - 28
                nm = names.get(sid, f"ship{sid}")
                sdir = OUT / "ships"
                sdir.mkdir(parents=True, exist_ok=True)
                im.save(sdir / f"ship_{sid:02d}_{nm}.png")
                n_ship += 1
        n_img += ok
        print(f"[ok] {fn}: {len(recs)} 记录, 解码 {ok} 张 → {gdir}")
    # 25 船拼合图 (船 ID 序)
    sdir = OUT / "ships"
    first = None
    ims = []
    for sid in range(25):
        nm = names.get(sid)
        f = sdir / f"ship_{sid:02d}_{nm}.png"
        if not f.exists():
            print(f"[warn] 船 {sid} {nm} 图缺失")
            continue
        im = Image.open(f)
        if first is None:
            first = im.size
        ims.append(im)
    if ims and len(ims) == 25:
        w, h = ims[0].size
        sheet = Image.new("RGB", (w * 25, h), (0, 0, 0))
        for i, im in enumerate(ims):
            sheet.paste(im, (i * w, 0))
        sheet.save(sdir / "ships_sheet.png")
        print(f"[ok] 25 船拼合图 → {sdir/'ships_sheet.png'} ({w*25}x{h})")
    print(f"总计: 图像 {n_img} 张, 船图 {n_ship} 张, 宽松恢复 {n_tr} 张")


if __name__ == "__main__":
    main()
