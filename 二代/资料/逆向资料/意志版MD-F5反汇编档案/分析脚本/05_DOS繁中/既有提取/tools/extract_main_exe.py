#!/usr/bin/env python3
"""从 MAIN.EXE 提取内嵌文本表：船名、港口名、物品、武器、人物、爵位、技能等。
配合 tables/koei_cht_reconstructed.json 码表把 KOEI 2 字节码解码为繁体中文。"""
import io
import json
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

GAME = Path(r"E:/Games/大航海时代2/sea2")
OUT = Path(r"E:/Games/大航海时代2_extracted/tables")
MAIN = (GAME / "MAIN.EXE").read_bytes()
CM = {int(k, 16): v for k, v in
      json.loads((OUT / "koei_cht_reconstructed.json").read_text(encoding="utf-8")).items()}


def decode_codes(bs):
    """码序列 → (字符串, 未知码列表)"""
    s, unk, i = "", [], 0
    while i + 1 < len(bs):
        c = (bs[i] << 8) | bs[i + 1]
        s += CM.get(c, "?")
        if c not in CM:
            unk.append(c)
        i += 2
    return s, unk


def scan_runs(data, min_codes=2, start=0, end=None):
    """扫描所有可解码码串（>=min_codes 个连续码对）"""
    end = end or len(data)
    res, i = [], start
    while i < end - 1:
        if data[i] >= 0x80 and ((data[i] << 8) | data[i + 1]) in CM:
            j, s = i, ""
            while j < end - 1 and data[j] >= 0x80:
                c = (data[j] << 8) | data[j + 1]
                if c in CM:
                    s += CM[c]
                    j += 2
                else:
                    break
            if len(s) >= min_codes:
                res.append((i, s))
                i = j
            else:
                i += 2
        else:
            i += 1
    return res


def extract_ships():
    """船名表 @0x42f52，22 字节定长记录：名字码 + 00 填充（含索引字节）+ 统计。"""
    base, stride, n = 0x42F52, 22, 25
    ships = []
    for i in range(n):
        rec = MAIN[base + i * stride: base + (i + 1) * stride]
        j = 0
        codes = []
        while j + 1 < len(rec) and rec[j] >= 0x80:
            codes.append((rec[j] << 8) | rec[j + 1])
            j += 2
        name, unk = decode_codes(bytes(b for c in codes for b in (c >> 8, c & 0xFF)))
        ships.append({"id": i, "name": name, "name_codes": ["%04x" % c for c in codes],
                      "unknown_codes": ["%04x" % c for c in unk]})
    return ships


def extract_ports():
    """港口名表 @0x432a8，22 字节定长记录。"""
    base, stride = 0x432A8, 22
    ports = []
    i = 0
    while base + (i + 1) * stride <= len(MAIN):
        rec = MAIN[base + i * stride: base + (i + 1) * stride]
        if rec[0] == 0:
            break
        j, codes = 0, []
        while j + 1 < len(rec) and rec[j] >= 0x80:
            codes.append((rec[j] << 8) | rec[j + 1])
            j += 2
        raw = bytes(b for c in codes for b in (c >> 8, c & 0xFF))
        name, unk = decode_codes(raw)
        ports.append({"id": i, "name": name,
                      "unknown_codes": ["%04x" % c for c in unk]})
        i += 1
    return ports


def extract_text_tables():
    """扫描 0x3c000 之后的全部码串（物品/武器/人物/爵位/技能区）。"""
    runs = scan_runs(MAIN, min_codes=2, start=0x3C000, end=0x45500)
    seen, out = set(), []
    for off, s in runs:
        if s in seen:
            continue
        seen.add(s)
        out.append({"offset": "0x%05x" % off, "text": s})
    return out


if __name__ == "__main__":
    ships = extract_ships()
    ports = extract_ports()
    texts = extract_text_tables()
    payload = {
        "source": "MAIN.EXE (E:/Games/大航海时代2/sea2, DOS 繁中版)",
        "charmap": "tables/koei_cht_reconstructed.json",
        "ships": ships,
        "ports": ports,
        "embedded_texts": texts,
    }
    out = OUT / "main_exe_tables.json"
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"船名: {len(ships)} 艘")
    for s in ships:
        print(f"  {s['id']:2d} {s['name']}" + (f"  未知码 {s['unknown_codes']}" if s["unknown_codes"] else ""))
    print(f"港口名: {len(ports)} 个")
    unk_ports = [p for p in ports if p["unknown_codes"]]
    print(f"  含未知码: {len(unk_ports)} 个")
    print(f"内嵌文本串: {len(texts)} 条 → {out}")