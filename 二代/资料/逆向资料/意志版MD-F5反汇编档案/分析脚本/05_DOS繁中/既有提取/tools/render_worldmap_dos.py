"""渲染 sea2 完整世界地图（WORLDMAP.LZW + DATA1.LZW + MAIN.EXE 调色板）。

移植研究仓库 scripts/draw-world-map 管线（KOEI 引擎通用）：
1. WORLDMAP 块解析 → 大瓦片图（每部分 540×360）。
2. DATA1.018 → 大瓦片表（256 大瓦片 × 4 规则瓦片索引）。
3. DATA1.011 前一半 → 128 规则瓦片（16×16，4bpp 平面）调色板索引。
4. expandTileMap 2×2 → 1080×720 规则瓦片图。
5. keepLandTiles（大瓦片 ≥0x10 时只保留 ≥0x34 的规则瓦片）。
6. applyCoastTable（DATA1.010 海岸表，8 邻居签名 + 气候偏移 + 沙漠扩散）。
7. restoreFixedLargeTiles（大瓦片 ≥0x13 恢复原样）。
8. 三部分横向合并（美洲 + 欧非 + 亚洲）→ 1080×2160 规则瓦片。
9. 用 sea2 day 海面调色板（MAIN.EXE 0x4785C，经 BGR(0-15) 模式搜索定位）渲染。

输出（art_dos/worldmap/）：
- worldmap_full_day.png —— 全分辨率合并图（34560×17280，P 模式 16 色）
- worldmap_overview_day.png —— 概览（每规则瓦片 1px，2160×1080）
- worldmap_part{0,1,2}_day.png —— 各部分全分辨率（17280×11520）
- tables/sea2_worldmap_render.json —— 渲染参数与调色板

用法：python tools/render_worldmap_dos.py [--no-full]
（--no-full 跳过全分辨率图，仅出概览 + 各部分概览，省内存）
"""
from __future__ import annotations

import importlib.util
import io
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None  # 全分辨率世界地图超过默认解压限制

ROOT = Path(__file__).resolve().parents[1]
GAME = Path("E:/Games/大航海时代2/sea2")
OUT = ROOT / "art_dos" / "worldmap"
TABLES = ROOT / "tables"
LS11 = Path("E:/Games/大航海时代2外传_extracted/tools/ls11.py")
MAIN_EXE = GAME / "MAIN.EXE"

# 块结构
BLOCK_ROWS, BLOCK_COLS = 45, 30
BLOCK_H, BLOCK_W = 12, 12
BLOCK_DATA = BLOCK_ROWS * BLOCK_COLS * 2
NO_CORRECTIONS = 0x80
FIRST_TEMPLATE = 0x78
TEMPLATE_COUNT = 6
LAND_LARGE = 15

# 地形处理常量（研究仓库 world-map-processing.ts）
FIRST_FIXED_LARGE_TILE = 0x13
FIRST_KEPT_TILE = 0x34
FIRST_LAND_TILE = 0x29
DESERT = 0x59
DESERT_OFFSET = 0x18
WATER_TABLE = 0x100
REGULAR_TILE = 16

# sea2 day 海面调色板（MAIN.EXE 文件偏移 0x4785C，BGR 0-15 存储）
DAY_PALETTE_FILE_OFFSET = 0x4785C


def _load_ls11():
    spec = importlib.util.spec_from_file_location("ls11", str(LS11))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载 ls11: {LS11}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _bit(data: bytes, index: int) -> int:
    return (data[index // 8] >> (7 - (index % 8))) & 1


def _channel(v: int) -> int:
    """VGA 0-15 色通道 → 8 位（研究仓库 tilesets.ts channel()）。"""
    dac = v << 2
    return ((dac << 2) | (dac >> 4)) & 0xFF


def read_day_palette() -> list[tuple[int, int, int]]:
    """从 sea2 MAIN.EXE 读 day 海面调色板（16 色 RGB）。"""
    exe = MAIN_EXE.read_bytes()
    pal = []
    for c in range(16):
        base = DAY_PALETTE_FILE_OFFSET + c * 3
        blue, red, green = exe[base], exe[base + 1], exe[base + 2]
        pal.append((_channel(red), _channel(green), _channel(blue)))
    return pal


def read_large_tiles(d18: bytes) -> bytearray:
    """DATA1.018 → 256 大瓦片 × 4 规则瓦片索引。"""
    tiles = bytearray(256 * 4)
    for tile in range(16):
        for bit in range(4):
            tiles[tile * 4 + bit] = 0 if (tile & (1 << (3 - bit))) == 0 else 65
    src = 16 * 4
    for tile in range(16, 256):
        for i in range(4):
            rt = d18[src + i]
            tiles[tile * 4 + i] = 0 if rt > 128 else rt
        src += 4
    return tiles


def read_regular_tile_indices(d11: bytes) -> bytearray:
    """DATA1.011 前一半 → 128 规则瓦片（16×16）调色板索引。"""
    half = d11[: len(d11) // 2]
    ppT = REGULAR_TILE * REGULAR_TILE
    tile_count = (len(half) * 8) // (ppT * 4)
    out = bytearray(tile_count * ppT)
    for tile in range(tile_count):
        for px in range(ppT):
            pi = 0
            for pl in range(4):
                b = (tile * 4 + pl) * ppT + px
                pi |= _bit(half, b) << pl
            out[tile * ppT + px] = pi
    return out


def _block_template(number: int) -> bytearray:
    blk = bytearray(BLOCK_H * BLOCK_W)
    for r in range(BLOCK_H):
        for c in range(BLOCK_W):
            is_land = (
                (number == 0 and c < 6) or (number == 1 and c >= 6)
                or (number == 2 and r < 6) or (number == 3 and r >= 6)
                or number == 4
            )
            blk[r * BLOCK_W + c] = LAND_LARGE if is_land else 0
    return blk


def parse_worldmap(member: bytes) -> bytearray:
    """WORLDMAP 成员 → 540×360 大瓦片图（行优先）。"""
    width = BLOCK_COLS * BLOCK_W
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
        br, bc = bi // BLOCK_COLS, bi % BLOCK_COLS
        for r in range(BLOCK_H):
            dst = (br * BLOCK_H + r) * width + bc * BLOCK_W
            grid[dst:dst + BLOCK_W] = block[r * BLOCK_W:(r + 1) * BLOCK_W]
    return grid


def expand_tile_map(large_map: bytearray, lm_w: int, lm_h: int,
                    large_tiles: bytearray) -> np.ndarray:
    """大瓦片图 → 2×2 规则瓦片图（1080×720），numpy 向量化。"""
    lm = np.frombuffer(bytes(large_map), dtype=np.uint8).reshape(lm_h, lm_w)
    lt = np.frombuffer(bytes(large_tiles), dtype=np.uint8).reshape(256, 4)
    # 每个大瓦片 → 4 个规则瓦片 (2×2)
    quad = lt[lm]  # (lm_h, lm_w, 4)
    out = np.zeros((lm_h * 2, lm_w * 2), dtype=np.uint8)
    out[0::2, 0::2] = quad[:, :, 0]
    out[0::2, 1::2] = quad[:, :, 1]
    out[1::2, 0::2] = quad[:, :, 2]
    out[1::2, 1::2] = quad[:, :, 3]
    return out


def climate_offset(row: int) -> int:
    block_row = row // 24
    if block_row == 0 or block_row == 44:
        return 0x10
    return 0 if 14 <= block_row <= 30 else 8


def climate_offsets(rows: int) -> np.ndarray:
    return np.array([climate_offset(r) for r in range(rows)], dtype=np.uint8)


def keep_land_tiles(expanded: np.ndarray, large_map: bytearray, lm_w: int,
                    rows: int, cols: int) -> np.ndarray:
    data = expanded.copy()
    lm = np.frombuffer(bytes(large_map), dtype=np.uint8).reshape(rows // 2, lm_w)
    # 上采样到大瓦片网格 (rows, cols)
    lm_up = np.repeat(np.repeat(lm, 2, axis=0), 2, axis=1)
    mask = (lm_up >= 0x10) & (data < FIRST_KEPT_TILE)
    data[mask] = 0
    return data


def _neighbor_signature(land: np.ndarray) -> np.ndarray:
    """8 邻居陆地签名（研究仓库位序），numpy shift 实现。"""
    p = np.pad(land, 1, mode="edge")  # 越界重复最近瓦片
    sig = np.zeros_like(land)
    sig |= (p[0:-2, 0:-2] << 7)  # (row-1, col-1)
    sig |= (p[0:-2, 1:-1] << 6)  # (row,   col-1)
    sig |= (p[0:-2, 2:]   << 5)  # (row+1, col-1)
    sig |= (p[1:-1, 2:]   << 4)  # (row+1, col)
    sig |= (p[1:-1, 2:]   << 3)  # (row+1, col+1)  -- 注意与研究仓库一致
    sig |= (p[1:-1, 1:-1] << 2)  # (row,   col+1)
    sig |= (p[2:,   1:-1] << 1)  # (row-1, col+1)  -- 研究仓库如此（含其 shift 布局）
    sig |= (p[2:,   0:-2])       # (row-1, col)
    return sig


def apply_coast_table(data: np.ndarray, coast: bytes, rows: int, cols: int,
                      climate: np.ndarray) -> np.ndarray:
    """海岸表 pass（研究仓库 0x277C0）。沙漠扩散以原图近似（非原地），
    其余（签名/查表/气候偏移）精确。"""
    land = (data >= FIRST_LAND_TILE).astype(np.uint8)
    sig = _neighbor_signature(land)
    # 水面加 WATER_TABLE
    idx = sig.astype(np.int32) + np.where(land == 1, 0, WATER_TABLE)
    coast_arr = np.frombuffer(coast, dtype=np.uint8)
    tile = coast_arr[np.clip(idx, 0, len(coast_arr) - 1)]
    # 沙漠邻接（基于原图 data，近似原地扩散）
    is_desert = (data == DESERT).astype(np.uint8)
    dp = np.pad(is_desert, 1, mode="constant", constant_values=0)
    beside = np.zeros_like(data, dtype=bool)
    beside |= (dp[0:-2, 1:-1] == 1)  # 上
    beside |= (dp[1:-1, 0:-2] == 1)  # 左
    beside |= (dp[1:-1, 2:] == 1)   # 右
    beside |= (dp[2:, 1:-1] == 1)   # 下
    skip = data >= DESERT
    offset = np.where(beside, DESERT_OFFSET, climate[:, None]).astype(np.uint8)
    out = np.where(tile == 0, 0, tile + offset).astype(np.uint8)
    out[skip] = data[skip]
    return out


def restore_fixed_large_tiles(world: np.ndarray, expanded: np.ndarray,
                              large_map: bytearray, lm_w: int, rows: int, cols: int) -> np.ndarray:
    lm = np.frombuffer(bytes(large_map), dtype=np.uint8).reshape(rows // 2, lm_w)
    lm_up = np.repeat(np.repeat(lm, 2, axis=0), 2, axis=1)
    mask = lm_up >= FIRST_FIXED_LARGE_TILE
    world[mask] = expanded[mask]
    return world


def render_tile_grid(tiles: np.ndarray, rows: int, cols: int,
                     tile_indices: "bytes | bytearray", palette: list) -> Image.Image:
    """规则瓦片图 → PNG（每瓦片 16×16 px，P 模式 16 色），numpy 向量化。"""
    ti = np.frombuffer(bytes(tile_indices), dtype=np.uint8).reshape(-1, REGULAR_TILE, REGULAR_TILE)
    pixel_grid = ti[tiles]  # (rows, cols, 16, 16)
    full = pixel_grid.transpose(0, 2, 1, 3).reshape(rows * REGULAR_TILE, cols * REGULAR_TILE)
    img = Image.new("P", (cols * REGULAR_TILE, rows * REGULAR_TILE))
    img.putpalette([v for rgb in palette for v in rgb] + [0] * (768 - 48))
    img.putdata(bytes(full.astype(np.uint8)))
    return img


def main() -> None:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    ls11 = _load_ls11()
    _, wm = ls11.decode_archive(str(GAME / "WORLDMAP.LZW"))
    _, d1 = ls11.decode_archive(str(GAME / "DATA1.LZW"))
    large_tiles = read_large_tiles(d1[18])
    tile_indices = read_regular_tile_indices(d1[11])
    coast = d1[10]
    palette = read_day_palette()

    lm_w, lm_h = BLOCK_COLS * BLOCK_W, BLOCK_ROWS * BLOCK_H  # 360×540
    rows, cols = lm_h * 2, lm_w * 2  # 1080×720
    climate = climate_offsets(rows)
    OUT.mkdir(parents=True, exist_ok=True)

    parts = []
    for i, member in enumerate(wm):
        large_map = parse_worldmap(member)
        expanded = expand_tile_map(large_map, lm_w, lm_h, large_tiles)
        kept = keep_land_tiles(expanded, large_map, lm_w, rows, cols)
        coasted = apply_coast_table(kept, coast, rows, cols, climate)
        world = restore_fixed_large_tiles(coasted, expanded, large_map, lm_w, rows, cols)
        parts.append(world)
        # 全分辨率（每瓦片 16px）
        render_tile_grid(world, rows, cols, tile_indices, palette).save(
            OUT / f"worldmap_part{i}_day.png")
        print(f"part{i}: {rows}×{cols} 规则瓦片 渲染完成")

    # 合并：美洲(2) + 欧非(0) + 亚洲(1) 横向
    combined_w = cols * 3
    combined = np.zeros((rows, combined_w), dtype=np.uint8)
    combined[:, 0:cols] = parts[2]
    combined[:, cols:2 * cols] = parts[0]
    combined[:, 2 * cols:3 * cols] = parts[1]
    render_tile_grid(combined, rows, combined_w, tile_indices, palette).save(
        OUT / "worldmap_full_day.png")
    print(f"合并全图: {combined_w * 16}×{rows * 16}")
    # 概览缩略图（宽 2160，便于查看）
    full_img = Image.open(OUT / "worldmap_full_day.png").convert("RGB")
    full_img.resize((2160, rows), Image.Resampling.LANCZOS).save(
        OUT / "worldmap_overview_day.png")
    print(f"概览缩略图: 2160×{rows}")

    (TABLES / "sea2_worldmap_render.json").write_text(
        json.dumps({
            "source": "sea2 WORLDMAP.LZW + DATA1.LZW(010/011/018) + MAIN.EXE",
            "palette": {"name": "day", "main_exe_offset": hex(DAY_PALETTE_FILE_OFFSET),
                        "colors": [f"#{r:02x}{g:02x}{b:02x}" for r, g, b in palette]},
            "pipeline": "WORLDMAP块→大瓦片图→expandTileMap(2×2)→keepLandTiles→applyCoastTable→restoreFixedLargeTiles→合并(美洲+欧非+亚洲)",
            "part_grid": [rows, cols],
            "combined_grid": [rows, combined_w],
            "outputs": ["worldmap_full_day.png", "worldmap_overview_day.png",
                        "worldmap_part{0,1,2}_day.png"],
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"完成 -> {OUT}")


if __name__ == "__main__":
    main()