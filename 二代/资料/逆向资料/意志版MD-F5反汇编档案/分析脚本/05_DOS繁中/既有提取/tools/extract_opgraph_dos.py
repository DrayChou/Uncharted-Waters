"""解码 sea2 (DOS 繁中原版) OPGRAPH.LZW —— OPEN.EXE 开场动画图。

背景 (2026-12-24):
  早期假设「KAO 0–5 = 六主角头像」不成立。研究仓库 scripts/intro/trace.py 证实:
  OPEN.EXE 的开场人物场景图由例程 0x48C7 从 **OPGRAPH** 解码 (非 KAO)。
  sea2 的 OPGRAPH.LZW 经 ls11.decode_archive 得 14 个成员; 每成员开头为
  大端 u32 偏移表 (4*record), 指向各记录头 (u16LE w, u16LE h, 8×u16 调色板表,
  RLE 像素)。记录格式与 GRAPH.DAT 相同, 复用 extract_graph_dos.decode_graph_record
  (研究仓库 scripts/opening/index.ts 亦从 graph-format.js 引入同一解码器)。

  开场人物顺序 (研究仓库 intro/index.ts CHAPTERS, 英文版): João, Catalina, Otto,
  Ernst, Pietro, Ali。繁中名 (OPEN.EXE 文本): 奧托·斯賓諾拉 / 卡特琳娜·艾蘭茨 /
  恩斯特·洛佩斯 / 皮耶德·康迪 / 阿蘭·維斯特 / 約翰·法雷爾。

输出:
  art_dos/opgraph/opgraph_m<成员>_r<记录>_<宽>x<高>.png
  art_dos/opgraph/opgraph_sheet.png   全体缩略拼合 (便于目检)
"""
from __future__ import annotations

import importlib.util
import struct
import sys
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parent.parent
GAME = Path(r"E:/Games/大航海时代2/sea2")
LS11 = Path(r"E:/Games/大航海时代2外传_extracted/tools/ls11.py")
OUT = REPO / "art_dos" / "opgraph"


def _ls11():
    spec = importlib.util.spec_from_file_location("ls11", LS11)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载 ls11: {LS11}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _graph_decoder():
    sys.path.insert(0, str(REPO / "tools"))
    import extract_graph_dos as eg
    return eg.decode_graph_record


def records_of(m: bytes):
    """解析成员开头的偏移表, 返回 [(offset, w, h)]。

    偏移表: 第 i 项 = 大端 u32 @ 4*i, 指向记录头 (u16LE w, u16LE h)。
    记录顺序存放, 故 offset 应单调递增; 越过表区后读到的是像素数据,
    以「非单调 / 越界 / w·h 不合理」为终止条件。
    """
    recs = []
    prev = 0
    for i in range(400):
        if 4 * i + 4 > len(m):
            break
        o = struct.unpack_from(">I", m, 4 * i)[0]
        if o <= prev or o + 4 > len(m):
            break
        w, h = struct.unpack_from("<HH", m, o)
        if not (0 < w <= 1024 and 0 < h <= 600):
            break
        recs.append((o, w, h))
        prev = o
    return recs


def main():
    ls11 = _ls11()
    decode_graph_record = _graph_decoder()
    _, members = ls11.decode_archive(GAME / "OPGRAPH.LZW")
    OUT.mkdir(parents=True, exist_ok=True)

    thumbs = []
    total = 0
    for mi, m in enumerate(members):
        recs = records_of(m)
        saved = 0
        for ri, (o, w, h) in enumerate(recs):
            next_o = recs[ri + 1][0] if ri + 1 < len(recs) else len(m)
            try:
                dw, dh, im = decode_graph_record(m[o:next_o])
            except Exception as e:  # 记录边界异常时跳过, 不中断整体
                print(f"  [skip] m{mi} r{ri}: {type(e).__name__}: {e}")
                continue
            name = f"opgraph_m{mi:02d}_r{ri:02d}_{dw}x{dh}.png"
            im.save(OUT / name)
            thumbs.append((name, im))
            saved += 1
            total += 1
        print(f"成员{mi:2d}: {len(m):6d} 字节, {len(recs)} 记录, 存 {saved}")

    # 拼合缩略图 (每行最多 8 张, 缩至 1/2)
    if thumbs:
        cell_w, cell_h = 0, 0
        scaled = []
        for name, im in thumbs:
            s = im.resize((max(1, im.width // 2), max(1, im.height // 2)))
            scaled.append(s)
            cell_w = max(cell_w, s.width)
            cell_h = max(cell_h, s.height)
        cols = 8
        rows = (len(scaled) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), (0, 0, 0))
        for i, s in enumerate(scaled):
            sheet.paste(s, ((i % cols) * cell_w, (i // cols) * cell_h))
        sheet.save(OUT / "opgraph_sheet.png")
        print(f"\n拼合图 → {OUT/'opgraph_sheet.png'} ({sheet.width}x{sheet.height})")

    print(f"\n[ok] OPGRAPH 共 {total} 张 → {OUT}")


if __name__ == "__main__":
    main()
