"""提取 sea2 港湾城镇地图（PORTMAP.LZW + PORTCHIP.LZW + CHIP_NO.DAT）。

格式（参照研究仓库 scripts/ports/index.ts，KOEI 引擎通用）：
- PORTMAP.nnn：96×96 个瓦片索引（每字节一个瓦片号），共 9216 B；瓦片号 0–239。
- PORTCHIP：tileset N = 成员 2N（30720 B = 240 瓦片 × 16×16 px × 4bpp VGA 平面）；
  与之交替的 4 B 成员为可走性数据，不渲染。
- CHIP_NO.DAT：100 B，每字节一个港湾（0–99）的 tileset 号（0–6）；港湾 100（补给港）
  固定用 tileset 3（MAIN.EXE 0xDD9F）。
- 调色板：游戏内固定 16 色（day），研究仓库对英文版硬编码；繁中版沿用同一套美术调色板。
  瓦片索引全部落在 0–239、合成图色彩合理（水/陆/建筑），佐证格式与调色板正确。

输出：
- art_dos/portmaps/portmap_NNN.png（101 张，1536×1536，P 模式 16 色无损）
- art_dos/portmaps/port_tilesets_day.png（7 个 tileset 的 day 调色板瓦片条）
- tables/sea2_portmap_index.json（港湾→tileset→PORTMAP 成员映射）

用法：python tools/extract_portmaps_dos.py
"""
from __future__ import annotations

import importlib.util
import io
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
GAME = Path("E:/Games/大航海时代2/sea2")
OUT = ROOT / "art_dos" / "portmaps"
TABLES = ROOT / "tables"
LS11 = Path("E:/Games/大航海时代2外传_extracted/tools/ls11.py")

# 游戏内固定 16 色（day），取自研究仓库 scripts/ports/index.ts paletteHex.day
DAY_HEX = [
    "000000", "717192", "00A261", "0082F3", "D34100", "A26100", "F3A261", "00B261",
    "0041D3", "0041C3", "00A2F3", "007161", "D361A2", "E3B251", "F3E3D3", "F3E3D3",
]
DAY_PAL = [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in DAY_HEX]

TOWN_TILES = 96          # 每边瓦片数
TILE_PX = 16             # 瓦片边长（像素）
TILES_PERSET = 240       # 每个 tileset 的瓦片数
SUPPLY_PORT_TILESET = 3  # 港湾 100（补给港）固定 tileset


def _load_ls11():
    spec = importlib.util.spec_from_file_location("ls11", str(LS11))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载 ls11: {LS11}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _bit(data: bytes, index: int) -> int:
    return (data[index // 8] >> (7 - (index % 8))) & 1


def decode_planar_indexed(data: bytes, pixels_per_block: int, planes: int) -> bytearray:
    """VGA 平面格式 → 每像素 4bpp 索引值（0–15）。"""
    block_bits = pixels_per_block * planes
    blocks = (len(data) * 8) // block_bits
    out = bytearray(blocks * pixels_per_block)
    for blk in range(blocks):
        base = blk * block_bits
        for px in range(pixels_per_block):
            v = 0
            for pl in range(planes):
                v = (v << 1) | _bit(data, base + px + pl * pixels_per_block)
            out[blk * pixels_per_block + px] = v
    return out


def decode_tileset(member: bytes) -> bytearray:
    """30720 B → 240 瓦片 × 256 像素的索引数组（每瓦片 16×16）。"""
    return decode_planar_indexed(member, 256, 4)


def compose_town(map_bytes: bytes, tiles: bytearray) -> bytearray:
    """96×96 瓦片索引 → 1536×1536 像素索引数组。"""
    size = TOWN_TILES * TILE_PX
    img = bytearray(size * size)
    for cell in range(TOWN_TILES * TOWN_TILES):
        t = map_bytes[cell]
        x = (cell % TOWN_TILES) * TILE_PX
        y = (cell // TOWN_TILES) * TILE_PX
        src = t * 256
        for row in range(TILE_PX):
            dst = ((y + row) * size + x)
            img[dst:dst + TILE_PX] = tiles[src + row * TILE_PX: src + (row + 1) * TILE_PX]
    return img


def indexed_png(indices: bytearray, size: int) -> Image.Image:
    im = Image.new("P", (size, size))
    pal: list[int] = []
    for rgb in DAY_PAL:
        pal.extend(rgb)
    pal.extend([0] * (768 - len(pal)))
    im.putpalette(pal)
    im.putdata(list(indices))
    return im


def main() -> None:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    ls11 = _load_ls11()
    _, chip = ls11.decode_archive(str(GAME / "PORTCHIP.LZW"))
    _, pmap = ls11.decode_archive(str(GAME / "PORTMAP.LZW"))
    chipno = (GAME / "CHIP_NO.DAT").read_bytes()

    OUT.mkdir(parents=True, exist_ok=True)

    # 解码 7 个 tileset（成员 2N）
    tilesets = {}
    for s in range(7):
        m = chip[s * 2]
        if len(m) != 30720:
            raise ValueError(f"tileset {s} 尺寸异常 {len(m)}")
        tilesets[s] = decode_tileset(m)

    # tileset 条（day 调色板，7 个 tileset 横排，每个 240 瓦片 = 15 列 × 16 行）
    strip_w = 15 * TILE_PX * 7
    strip_h = 16 * TILE_PX
    strip = bytearray(strip_w * strip_h)
    for s in range(7):
        tiles = tilesets[s]
        for t in range(TILES_PERSET):
            col = t % 15
            row = t // 15
            for r in range(TILE_PX):
                src = (t * 256 + r * 16)
                dst = ((row * TILE_PX + r) * strip_w + col * TILE_PX * s + col * TILE_PX)
                strip[dst:dst + TILE_PX] = tiles[src:src + TILE_PX]
    sim = Image.new("P", (strip_w, strip_h))
    pal: list[int] = []
    for rgb in DAY_PAL:
        pal.extend(rgb)
    pal.extend([0] * (768 - len(pal)))
    sim.putpalette(pal)
    sim.putdata(list(strip))
    sim.save(OUT / "port_tilesets_day.png")

    # 合成 101 张港湾图
    mapping = []
    for idx in range(len(pmap)):
        ts = chipno[idx] if idx < 100 else SUPPLY_PORT_TILESET
        size = TOWN_TILES * TILE_PX
        indices = compose_town(pmap[idx], tilesets[ts])
        indexed_png(indices, size).save(OUT / f"portmap_{idx:03d}.png")
        mapping.append({
            "port_index": idx,
            "tileset": ts,
            "portmap_member_bytes": len(pmap[idx]),
            "image": f"art_dos/portmaps/portmap_{idx:03d}.png",
            "size": [size, size],
        })

    (TABLES / "sea2_portmap_index.json").write_text(
        json.dumps({
            "source": "sea2 PORTMAP.LZW + PORTCHIP.LZW + CHIP_NO.DAT",
            "format": "PORTMAP=96×96 瓦片索引(0–239); PORTCHIP tileset=成员2N(240瓦片×16×16×4bpp); CHIP_NO.DAT=港湾→tileset",
            "palette": "游戏内固定 16 色 day（研究仓库 paletteHex.day，繁中版沿用）",
            "count": len(mapping),
            "supply_port": {"index": 100, "tileset": SUPPLY_PORT_TILESET, "note": "补给港固定 tileset 3"},
            "ports": mapping,
        }, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"提取完成: {len(mapping)} 张港湾图 + tileset 条 -> {OUT}")
    print(f"映射表 -> tables/sea2_portmap_index.json")


if __name__ == "__main__":
    main()