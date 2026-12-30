#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""解码 sea2 (DOS 繁中原版) KAO.LZW 中的头像 / 发现物 / 物品图标。

布局 (与英文版 raw/KAO 逐字节对齐验证):
  KAO.000-127  头像      64x80   3bpp planar (8 色调色板 palette3)
  KAO.128-212  发现物图标 48x48  3bpp planar   (= EN KAO.128-212)
  KAO.213-255  物品图标   48x48  3bpp planar   (= EN KAO.227-269, slice s -> KAO.213+s)

物品名 <-> 图标对应: sea2 物品表 (DATA1.LZW 成员15 @0x075b4, stride 20) 与英文版
MAIN.EXE 物品表 (@277192) 按索引 99/99 对齐 (price/rating/category 全等), 故
sea2 物品 i 的图标 = KAO.(213 + EN_slice(i))。

解码算法移植自研究仓库 scripts/shared.ts decodePlanar + scripts/portraits-items-discoveries。
"""
from __future__ import annotations

import importlib.util
import io
import json
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

REPO = Path(__file__).resolve().parent.parent
SEA2 = Path(r"E:/Games/大航海时代2/sea2")
LS11 = Path(r"E:/Games/大航海时代2外传_extracted/tools/ls11.py")
OUT = REPO / "art_dos" / "kao"

# palette3 (研究仓库 scripts/portraits-items-discoveries/index.ts)
PALETTE3 = [
    (0x00, 0x00, 0x00),
    (0x00, 0xA0, 0x60),
    (0xD0, 0x40, 0x00),
    (0xF0, 0xA0, 0x60),
    (0x00, 0x40, 0xD0),
    (0x00, 0xA0, 0xF0),
    (0xD0, 0x60, 0xA0),
    (0xF0, 0xE0, 0xD0),
]


def _ls11():
    spec = importlib.util.spec_from_file_location("ls11", LS11)
    assert spec is not None and spec.loader is not None, f"无法加载 LS11 模块: {LS11}"
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def bit(b: bytes, i: int) -> int:
    return (b[i // 8] >> (7 - (i % 8))) & 1


def decode_planar(data: bytes, pixels_per_block: int = 8, planes: int = 3,
                  palette=PALETTE3) -> bytes:
    """移植 shared.ts decodePlanar: 返回线性 RGB 字节 (行优先)。"""
    block_bits = pixels_per_block * planes
    blocks = (len(data) * 8) // block_bits
    out = bytearray(blocks * pixels_per_block * 3)
    for block in range(blocks):
        base = block * block_bits
        for pixel in range(pixels_per_block):
            value = 0
            for plane in range(planes):
                value = (value << 1) | bit(data, base + pixel + plane * pixels_per_block)
            r, g, b = palette[value]
            idx = (block * pixels_per_block + pixel) * 3
            out[idx] = r
            out[idx + 1] = g
            out[idx + 2] = b
    return bytes(out)


def decode_kao(data: bytes, width: int, height: int) -> Image.Image:
    raw = decode_planar(data, 8, 3)
    assert len(raw) == width * height * 3, f"{len(raw)} != {width*height*3}"
    return Image.frombytes("RGB", (width, height), raw)


def sheet(images, cols, cell_w, cell_h, label_h=0, labels=None):
    rows = (len(images) + cols - 1) // cols
    W = cols * cell_w
    H = rows * (cell_h + label_h)
    canvas = Image.new("RGB", (W, H), (24, 24, 28))
    draw = ImageDraw.Draw(canvas)
    for i, img in enumerate(images):
        cx = (i % cols) * cell_w
        cy = (i // cols) * (cell_h + label_h)
        canvas.paste(img, (cx, cy))
        draw.rectangle([cx, cy, cx + cell_w - 1, cy + cell_h - 1], outline=(70, 70, 80))
        if labels and i < len(labels):
            draw.text((cx + 1, cy + cell_h + 1), labels[i], fill=(230, 230, 230))
    return canvas


def knames(b: bytes, p: int, maxlen: int = 14, cm=None) -> str:
    if cm is None:
        cm = {}
    out = []
    i = p
    while i < p + maxlen:
        c = b[i]
        if c == 0:
            break
        if c < 0x80:
            out.append(chr(c))
            i += 1
        else:
            if i + 1 >= len(b):
                break
            code = (b[i] << 8) | b[i + 1]
            out.append(cm.get(f"{code:04x}", f"<{code:04x}>"))
            i += 2
    return "".join(out)


# 英文版物品表 slice (索引 0..98, 与 sea2 逐位对齐; 来源 MAIN.EXE @277192)
EN_SLICES = [
    0, 1, 2, 3, 3, 3, 5, 6, 7, 8, 9, 10, 4, 2, 9, 5, 11, 12, 13, 14,
    15, 16, 17, 18, 19, 20, 10, 19, 0, 24, 24, 24, 24, 24, 24, 25, 25, 25, 25, 25,
    25, 21, 22, 23, 30, 22, 0, 0, 0, 0, 32, 33, 38, 34, 27, 35, 36, 37, 27, 30,
    28, 39, 40, 31, 30, 28, 29, 31, 41, 29, 22, 22, 22, 7, 2, 14, 4, 6, 13, 0,
    26, 26, 26, 26, 26, 26, 26, 26, 26, 26, 42, 31, 42, 42, 42, 42, 4, 42, 39, 0,
]
EN_NAMES = [
    "Dagger", "Short Sword", "Long Sword", "Rapier", "Epee", "Estock", "Short Saber",
    "Scimitar", "Japanese Sword", "Cutlass", "Broad Sword", "Blue Crescent", "Flamberge",
    "Basterd Sword", "Claymore", "Saber", "Leather Armor", "Chain Mail", "Half Plate",
    "Plate Mail", "Quadrant", "Sextant", "Theodolite", "Pocket Watch", "Telescope", "Cat",
    "Golden Dragon", "Telescope(2)", "null", "Marque (P)", "Marque (S)", "Marque (O)",
    "Marque (E)", "Marque (I)", "Marque (H)", "Tax Permit (P)", "Tax Permit (S)",
    "Tax Permit (O)", "Tax Permit (E)", "Tax Permit (I)", "Tax Permit (H)", "Rat Poison",
    "Balm", "Lime Juice", "Royal Crown", "Balm(2)", "Expiation", "Pardon", "null(2)",
    "null(3)", "Silk Shawl", "China Dress", "Aqua Tiara", "Platinum Comb", "Ermine Coat",
    "Circlet", "Peacock Fan", "Silk Scarf", "Velvet Coat", "Diamond Crown", "Mermaid Bangle",
    "Ruby Scepter", "Candleholder", "Jade Jewelbox", "Crown of Glory", "Gold Bracelet",
    "Sapphire Ring", "Malachite Box", "Garnet Brooch", "Ruby Ring", "106", "bendadecan",
    "chakuses", "Magic Muramasa", "Rune Blade", "Crusader Armor", "Crusader Sword",
    "Siva's Sword", "Errol's Plate", "Reserve", "Map of Mask", "Map of Table",
    "Map of Statue", "Map of Plate", "Map of Crystal", "Map of Pot", "Map of Sword",
    "Medallion Map", "Map of Staff", "Old Map", "Gold Mask", "Jade Table", "Statue of Eyes",
    "Obsidian Plate", "Dark Crystal", "Pot of Fire", "Sword of Fate", "Gold Medallion",
    "Poseidon's Staff", "Treasure Chest",
]


def load_item_table(cm):
    """解析 sea2 DATA1.LZW 成员15 物品表 @0x075b4, stride 20。"""
    ls11 = _ls11()
    _, members = ls11.decode_archive(SEA2 / "DATA1.LZW")
    m15 = members[15]
    base = 0x075B4
    recs = []
    k = 0
    while True:
        o = base + k * 20
        if o + 20 > len(m15):
            break
        price = struct.unpack_from("<H", m15, o)[0] * 100
        rating = m15[o + 2]
        cat = m15[o + 3]
        nm = knames(m15, o + 4, 14, cm)
        if not nm:
            break
        recs.append({"idx": k, "offset": o, "price": price, "rating": rating,
                     "cat": cat, "name": nm})
        k += 1
    return recs


def main():
    try:
        cm = json.loads((REPO / "tables" / "koei_cht_reconstructed.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise SystemExit(f"无法加载码表 koei_cht_reconstructed.json: {e}") from e
    ls11 = _ls11()
    _, kao = ls11.decode_archive(SEA2 / "KAO.LZW")
    print(f"KAO 成员: {len(kao)}")

    OUT.mkdir(parents=True, exist_ok=True)
    for sub in ("portraits", "discoveries", "items"):
        (OUT / sub).mkdir(exist_ok=True)

    # --- 头像 0-127 (64x80) ---
    portraits = []
    for i in range(128):
        img = decode_kao(kao[i], 64, 80)
        img.save(OUT / "portraits" / f"portrait_{i:03d}.png")
        portraits.append(img)
    sheet(portraits, 16, 64, 80).save(OUT / "portraits_sheet.png")
    print(f"头像: 128 张 64x80 -> portraits_sheet.png")

    # --- 发现物 128-212 (48x48) ---
    discoveries = []
    for i in range(128, 213):
        img = decode_kao(kao[i], 48, 48)
        img.save(OUT / "discoveries" / f"discovery_{i:03d}.png")
        discoveries.append(img)
    sheet(discoveries, 16, 48, 48).save(OUT / "discoveries_sheet.png")
    print(f"发现物图标: {len(discoveries)} 张 48x48 -> discoveries_sheet.png")

    # --- 物品 213-255 (48x48) + 名称对应 ---
    items_img = []
    for i in range(213, 256):
        img = decode_kao(kao[i], 48, 48)
        img.save(OUT / "items" / f"item_icon_{i:03d}.png")
        items_img.append(img)

    item_recs = load_item_table(cm)
    print(f"物品表: {len(item_recs)} 条")

    # 物品 -> 图标映射: sea2 idx i -> EN idx (i+1) -> slice -> KAO.(213+slice)
    # 关键发现 (2026-07-05 修正):
    #   * sea2 数值字段 (price u16 / rating / cat) 按索引与 EN 全等 (99/99) —— 数值表索引直接对应。
    #   * 但名称/slice 需 +1 位移: sea2[i] 语义 = EN[i+1] (sea2 跳过 EN[0] "Dagger" 占位)。
    #     证据: 短劍->Short Sword, 長劍->Long Sword, 土耳其彎刀->Scimitar, 日本刀->Japanese Sword,
    #           神劍->Rune Blade, 聖騎士甲->Crusader Armor, 假面地圖->Map of Mask, 最後的財寶->Treasure Chest。
    #   * 旧版 en_index (i if i<79 else i+1) 错误: 它让 sea2[0]短劍->EN[0]Dagger(slice0), 使短劍与宝箱共用图标。
    def en_index(i):
        return i + 1
    mapping = []
    for r in item_recs:
        i = r["idx"]
        ei = en_index(i)
        sl = EN_SLICES[ei] if ei < len(EN_SLICES) else None
        en_name = EN_NAMES[ei] if ei < len(EN_NAMES) else None
        kao_idx = 213 + sl if sl is not None else None
        mapping.append({
            "idx": i,
            "name_zh": r["name"],
            "name_en": en_name,
            "price": r["price"],
            "rating": r["rating"],
            "category": r["cat"],
            "slice": sl,
            "kao_icon": kao_idx,
            "icon_file": f"items/item_icon_{kao_idx:03d}.png" if kao_idx is not None else None,
        })
    (REPO / "tables" / "sea2_item_icon_map.json").write_text(
        json.dumps({"source": "DATA1.LZW m15 @0x075b4 + EN slice alignment",
                    "icon_base": 213, "count": len(mapping), "items": mapping},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    print("已保存 tables/sea2_item_icon_map.json")

    # 物品联络表 (按图标分组, 标注中文名)
    # 每个唯一 slice 一格, 标注该 slice 对应的所有物品名
    by_slice = {}
    for m in mapping:
        if m["slice"] is not None:
            by_slice.setdefault(m["slice"], []).append(m["name_zh"])
    n_slices = max(by_slice) + 1
    labeled = []
    labels = []
    for s in range(n_slices):
        img = decode_kao(kao[213 + s], 48, 48)
        labeled.append(img)
        names = by_slice.get(s, [])
        labels.append(f"s{s}: " + "/".join(names[:3]) + ("…" if len(names) > 3 else ""))
    sheet(labeled, 12, 48, 48, label_h=12, labels=labels).save(OUT / "items_labeled_sheet.png")
    print(f"物品联络表: {n_slices} 个图标 -> items_labeled_sheet.png")

    # 汇总
    summary = {
        "portraits": {"count": 128, "size": "64x80", "kao_range": [0, 127],
                      "note": "头像; 61/128 已命名 (见 sea2_portrait_map.json / characters.json)"},
        "discoveries": {"count": 85, "size": "48x48", "kao_range": [128, 212],
                        "en_range": [128, 212],
                        "note": "发现物图标; 与 EN 逐字节相同; 中文名见 sea2_discoveries.json"},
        "items": {"count": 43, "size": "48x48", "kao_range": [213, 255],
                  "en_range": [227, 269],
                  "item_records": len(item_recs),
                  "note": "物品图标; 通过 EN slice 对齐映射到 99 条中文物品名"},
    }
    (OUT / "README.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("完成。输出:", OUT)


if __name__ == "__main__":
    main()
