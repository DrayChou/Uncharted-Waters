"""提取 sea2 世界地图瓦片图（WORLDMAP.LZW）—— 部分提取。

格式（参照研究仓库 scripts/draw-world-map/world-map-blocks.ts，KOEI 引擎通用）：
- 每个成员 = 一个大板块，开头 2700 B（45 行 × 30 列 × u16LE）为块偏移表
 （偏移自偏移表末尾计）；其后为 1350 个块数据。
- 每块以 1 字节头开始：bit7=1 表示无修正，低 7 位 = 0x78 + 模板号（0–5：
  左/右/上/下半陆、全陆、全海）；bit7=0 时后随 18 字节掩码（144 位，每位对应
  一个大瓦片）+ 每个置位字节一个替换瓦片号。
- 块 = 12×12 大瓦片；整图 = (45×12) 行 × (30×12) 列 = 540 × 360 大瓦片网格。
- 瓦片号 0=海、15=陆，其余为海岸/地形修正瓦片。
- 三成员对应三区域（研究仓库 combineWorldMaps：europeAfrica / asia / americas）。

本工具提取**瓦片图数据**并渲染**简化海陆视图**（海=蓝、陆=绿、修正=棕黄）。
完整渲染（带地形/港口/正确调色板）还需 DATA1.010（海岸表）/DATA1.011（瓦片索引）/
DATA1.018（大瓦片图形）+ MAIN.EXE 调色板（readSeaPalettes），属更大工程，未在此实现。

输出：
- art_dos/worldmap/worldmap_part{0,1,2}_*.png（简化海陆视图，360×540）
- tables/sea2_worldmap_tiles.json（三区域瓦片图 + 块结构说明）

用法：python tools/extract_worldmap_dos.py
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
OUT = ROOT / "art_dos" / "worldmap"
TABLES = ROOT / "tables"
LS11 = Path("E:/Games/大航海时代2外传_extracted/tools/ls11.py")

BLOCK_ROWS, BLOCK_COLS = 45, 30
BLOCK_H, BLOCK_W = 12, 12
BLOCK_DATA = BLOCK_ROWS * BLOCK_COLS * 2  # 2700 B 偏移表
NO_CORRECTIONS = 0x80
FIRST_TEMPLATE = 0x78
TEMPLATE_COUNT = 6
LAND = 15

PART_NAMES = ["part0_europe_africa", "part1_asia", "part2_americas"]
# 简化海陆视图配色（海/陆/修正瓦片）
COLOR_SEA = (0, 65, 195)
COLOR_LAND = (0, 178, 97)
COLOR_CORRECTION = (227, 178, 81)


def _load_ls11():
    spec = importlib.util.spec_from_file_location("ls11", str(LS11))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载 ls11: {LS11}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _block_template(number: int) -> bytearray:
    blk = bytearray(BLOCK_H * BLOCK_W)
    for r in range(BLOCK_H):
        for c in range(BLOCK_W):
            is_land = (
                (number == 0 and c < 6)
                or (number == 1 and c >= 6)
                or (number == 2 and r < 6)
                or (number == 3 and r >= 6)
                or number == 4
            )
            blk[r * BLOCK_W + c] = LAND if is_land else 0
    return blk


def parse_worldmap(member: bytes) -> bytearray:
    """解析一个 WORLDMAP 成员 → 540×360 大瓦片网格（行优先）。"""
    width = BLOCK_COLS * BLOCK_W  # 360
    grid = bytearray(BLOCK_ROWS * BLOCK_H * width)
    for bi in range(BLOCK_ROWS * BLOCK_COLS):
        cursor = BLOCK_DATA + int.from_bytes(member[bi * 2:bi * 2 + 2], "little")
        if cursor >= len(member):
            continue
        header = member[cursor]
        cursor += 1
        value = header & ~NO_CORRECTIONS
        if value < FIRST_TEMPLATE or value >= FIRST_TEMPLATE + TEMPLATE_COUNT:
            continue
        block = _block_template(value - FIRST_TEMPLATE)
        if (header & NO_CORRECTIONS) == 0:
            mask = member[cursor:cursor + BLOCK_H * BLOCK_W // 8]
            cursor += BLOCK_H * BLOCK_W // 8
            for idx in range(BLOCK_H * BLOCK_W):
                if (mask[idx >> 3] >> (7 - (idx & 7))) & 1 and cursor < len(member):
                    block[idx] = member[cursor]
                    cursor += 1
        block_row, block_col = bi // BLOCK_COLS, bi % BLOCK_COLS
        for r in range(BLOCK_H):
            dst = (block_row * BLOCK_H + r) * width + block_col * BLOCK_W
            grid[dst:dst + BLOCK_W] = block[r * BLOCK_W:(r + 1) * BLOCK_W]
    return grid


def render_land_sea(grid: bytearray, width: int, height: int) -> Image.Image:
    img = bytearray(width * height * 3)
    for i, t in enumerate(grid):
        color = COLOR_SEA if t == 0 else COLOR_LAND if t == LAND else COLOR_CORRECTION
        img[i * 3:i * 3 + 3] = bytes(color)
    return Image.frombytes("RGB", (width, height), bytes(img))


def main() -> None:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    ls11 = _load_ls11()
    _, members = ls11.decode_archive(str(GAME / "WORLDMAP.LZW"))
    OUT.mkdir(parents=True, exist_ok=True)

    width = BLOCK_COLS * BLOCK_W
    height = BLOCK_ROWS * BLOCK_H
    parts = []
    for i, member in enumerate(members):
        grid = parse_worldmap(member)
        render_land_sea(grid, width, height).save(OUT / f"worldmap_{PART_NAMES[i]}.png")
        land = grid.count(LAND)
        sea = grid.count(0)
        parts.append({
            "part": i,
            "name": PART_NAMES[i],
            "member_bytes": len(member),
            "grid": [height, width],
            "land_tiles": land,
            "sea_tiles": sea,
            "correction_tiles": len(grid) - land - sea,
            "image": f"art_dos/worldmap/worldmap_{PART_NAMES[i]}.png",
        })
        print(f"{PART_NAMES[i]}: {width}×{height}, 陆{land} 海{sea} 修正{len(grid)-land-sea}")

    (TABLES / "sea2_worldmap_tiles.json").write_text(
        json.dumps({
            "source": "sea2 WORLDMAP.LZW",
            "format": "成员=2700B块偏移表(45×30×u16LE)+1350块; 块=模板(0–5)+18B掩码+修正瓦片; 整图540×360大瓦片; 0=海 15=陆",
            "note": "简化海陆视图已渲染; 完整渲染需 DATA1.010/011/018 + MAIN.EXE 调色板（未实现）",
            "parts": parts,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"完成: 3 区域瓦片图 + 简化海陆视图 -> {OUT}")


if __name__ == "__main__":
    main()