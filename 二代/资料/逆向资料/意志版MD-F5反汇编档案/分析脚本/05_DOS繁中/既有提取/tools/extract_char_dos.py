"""提取 sea2 角色/市民精灵图（CHAR.LZW）。

格式（参照研究仓库 scripts/portraits-items-discoveries/index.ts，KOEI 引擎通用）：
- CHAR.000–005：各 5120 B = 8 帧；CHAR.006：15360 B = 24 帧（市民精灵）。
- 每帧 32×32 像素，分 4 个 16×16 象限；每象限 1280 bits =
  4 色平面 × 256 px + 1 透明平面 × 256 px（VGA 4bpp + 透明位）。
- 调色板 16  entries 中仅偶数索引着色（0=黑 2=绿 4=橙红 6=浅橙 8=蓝
  10=浅蓝 12=粉 14=米白）；实际不透明像素只用偶数索引，奇数仅见于透明像素
  （映射为黑，不影响可见内容）。
- 输出为帧条 strip：宽 = 帧数 × 32，高 = 32，RGBA（透明背景）。
- CHAR.006 的 24 帧 = 市民动画（研究仓库 townspeople.md：0–7 蓝帽女子、
  8–15 橙衣男子、16–17 挥手戴帽男、18–19 狗、20–21 戟守卫、22–23 老人）。

验证：每成员 bit 消耗 100%；不透明像素唯一色 = 8（与调色板吻合）；
透明背景比例 ~58%；char6 各帧内容互异。

输出：art_dos/char/char{0..6}.png（帧条，RGBA）。
用法：python tools/extract_char_dos.py
"""
from __future__ import annotations

import importlib.util
import io
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
GAME = Path("E:/Games/大航海时代2/sea2")
OUT = ROOT / "art_dos" / "char"
LS11 = Path("E:/Games/大航海时代2外传_extracted/tools/ls11.py")

# 偶数索引着色（研究仓库 charPalette）；奇数→黑（仅透明像素使用）
CHAR_PALETTE = {
    0: (0, 0, 0), 2: (0, 162, 97), 4: (211, 65, 0), 6: (243, 162, 97),
    8: (0, 65, 211), 10: (0, 162, 243), 12: (211, 97, 162), 14: (243, 227, 211),
}


def _load_ls11():
    spec = importlib.util.spec_from_file_location("ls11", str(LS11))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载 ls11: {LS11}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _bit(data: bytes, index: int) -> int:
    return (data[index // 8] >> (7 - (index % 8))) & 1


def decode_char(member: bytes, frames: int) -> bytearray:
    """解码一个 CHAR 成员 → frames×32 宽 × 32 高 RGBA 帧条。"""
    img = bytearray(frames * 32 * 32 * 4)
    pointer = 0
    for _frame in range(frames):
        for quad in range(4):
            for px in range(256):
                ci = 0
                for pl in range(4):
                    ci = (ci << 1) | _bit(member, pointer + px + pl * 256)
                transparent = _bit(member, pointer + px + 1024)
                x = (quad % 2) * 16 + px % 16
                y = (quad // 2) * 16 + px // 16
                t = (y * frames * 32 + _frame * 32 + x) * 4
                if transparent:
                    img[t:t + 4] = b"\x00\x00\x00\x00"
                else:
                    img[t:t + 4] = bytes(CHAR_PALETTE.get(ci, (0, 0, 0))) + b"\xff"
            pointer += 1280
    return img


def main() -> None:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    ls11 = _load_ls11()
    _, members = ls11.decode_archive(str(GAME / "CHAR.LZW"))
    OUT.mkdir(parents=True, exist_ok=True)
    for i, member in enumerate(members):
        frames = 8 if i < 6 else 24
        img = decode_char(member, frames)
        w = frames * 32
        Image.frombytes("RGBA", (w, 32), bytes(img)).save(OUT / f"char{i}.png")
        used = frames * 4 * 1280
        total = len(member) * 8
        print(f"char{i}: {frames} 帧, {w}×32, bit 消耗 {used}/{total} ({used * 100 // total}%)")
    print(f"完成: 7 个角色/市民精灵帧条 -> {OUT}")


if __name__ == "__main__":
    main()