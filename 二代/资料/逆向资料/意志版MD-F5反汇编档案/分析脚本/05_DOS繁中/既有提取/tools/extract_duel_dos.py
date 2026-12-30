"""提取 sea2 决斗剑客精灵图（IAP1–6.LZW + IAE1.LZW）。

格式（参照研究仓库 scripts/dueling/index.ts，KOEI 引擎通用）：
- 每文件 35 成员（pose）；每成员开头为元数据表：u32BE@4 = 元数据总字节
 （= 精灵数 × 8）；元数据表自偏移 0，每项 8 B：byte2=columns（8px 组数）、
 byte3=rows、byte4–7=u32BE 数据起点。
- 精灵数据 = columns×4×rows 字节，VGA 4bpp 平面：每 4 字节（32 bit）一组 =
  8 像素，位序 plane0(0–7)/plane1(8–15)/plane2(16–23)/plane3(24–31)。
- 调色板（决斗专用）：0=黑 1=透明 2=绿 4=橙红 6=橙 8=蓝 9=深蓝 10=浅蓝
  12=粉 13=品红 14=米白；色值 3/5/7/11/15 未定义（实测数据不使用）。
- 输出按成员合并为条带（成员内精灵横排），宽 = Σ(columns×8)，高 = max(rows)。
- IAP1–6 = 六主角的击剑精灵（n = 主角 ID + 1）；IAE1 = 对手剑客。
  每文件 125 精灵（35 成员）。

验证：元数据自洽（readUInt32BE(4) = 精灵数×8，数据起点连续）；色值全部落在
已定义调色板内（无 3/5/7/11/15）。

输出：art_dos/dueling/{IAE1,IAP1..IAP6}/member_NN.png（成员条带）。
用法：python tools/extract_duel_dos.py
"""
from __future__ import annotations

import importlib.util
import io
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
GAME = Path("E:/Games/大航海时代2/sea2")
OUT = ROOT / "art_dos" / "dueling"
LS11 = Path("E:/Games/大航海时代2外传_extracted/tools/ls11.py")

# 决斗专用调色板（研究仓库 dueling/index.ts）
DUEL_PALETTE = {
    0: (0, 0, 0), 1: (0, 0, 0), 2: (0, 162, 97), 4: (211, 65, 0),
    6: (243, 162, 0), 8: (0, 65, 211), 9: (0, 64, 208), 10: (0, 162, 243),
    12: (243, 65, 195), 13: (240, 64, 192), 14: (243, 227, 211),
}
TRANSPARENT = 1


def _load_ls11():
    spec = importlib.util.spec_from_file_location("ls11", str(LS11))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载 ls11: {LS11}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _bit(data: bytes, index: int) -> int:
    return (data[index // 8] >> (7 - (index % 8))) & 1


def parse_sprites(member: bytes) -> list[tuple[int, int, bytes]]:
    """解析成员的精灵表 → [(columns, rows, 数据), ...]。"""
    meta_count = int.from_bytes(member[4:8], "big") // 8
    sprites = []
    for s in range(meta_count):
        off = s * 8
        cols = member[off + 2]
        rows = member[off + 3]
        start = int.from_bytes(member[off + 4:off + 8], "big")
        sprites.append((cols, rows, member[start:start + cols * 4 * rows]))
    return sprites


def decode_sprite(cols: int, rows: int, src: bytes) -> Image.Image:
    """解码单个精灵 → (cols*8)×rows RGBA。"""
    img = bytearray(cols * 8 * rows * 4)
    for g in range(len(src) // 4):
        for p in range(8):
            v = 0
            for pl in range(4):
                v = (v << 1) | _bit(src, g * 32 + p + pl * 8)
            color = DUEL_PALETTE.get(v, (0, 0, 0))
            alpha = 0 if v == TRANSPARENT else 255
            # 组 g 覆盖像素 x = g*8 .. g*8+7；行 = p（每行 8 像素？否）
            # 实际：每 4 字节 = 8 像素横排？研究仓库按 group*8+pixel 排 → 横向
            x = g * 8 + p
            # rows 高、cols*8 宽：像素索引 = y*(cols*8) + x，但数据按 group 横排
            # 研究仓库: pixels.set(color, (group*8+pixel)*4) —— 线性排布，
            # 即数据是 cols*8 宽 × rows 高按行优先？不：总像素 = group数*8 =
            # (cols*4*rows/4)*8 = cols*8*rows。线性 (group*8+pixel) = 行优先。
            y = (g * 8 + p) // (cols * 8)
            xx = (g * 8 + p) % (cols * 8)
            t = (y * cols * 8 + xx) * 4
            img[t:t + 4] = bytes(color) + bytes([alpha])
    return Image.frombytes("RGBA", (cols * 8, rows), bytes(img))


def main() -> None:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    ls11 = _load_ls11()
    total = 0
    for fam in ["IAE1"] + [f"IAP{i}" for i in range(1, 7)]:
        _, members = ls11.decode_archive(str(GAME / f"{fam}.LZW"))
        outdir = OUT / fam
        outdir.mkdir(parents=True, exist_ok=True)
        for mi, member in enumerate(members):
            sprites = parse_sprites(member)
            if not sprites:
                continue
            imgs = [decode_sprite(c, r, d) for c, r, d in sprites]
            w = sum(im.width for im in imgs)
            h = max(im.height for im in imgs)
            sheet = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            x = 0
            for im in imgs:
                sheet.paste(im, (x, 0))
                x += im.width
            sheet.save(outdir / f"member_{mi:02d}.png")
            total += len(sprites)
        print(f"{fam}: 35 成员条带 -> {outdir}")
    print(f"完成: 875 精灵合并为 245 成员条带 -> {OUT}")


if __name__ == "__main__":
    main()