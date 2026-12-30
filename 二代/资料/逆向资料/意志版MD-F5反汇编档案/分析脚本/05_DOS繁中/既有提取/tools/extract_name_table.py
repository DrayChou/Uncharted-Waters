"""提取 sea2 NAME.TBL 角色名字表（96 记录 × 26 B）。

NAME.TBL 是 KOEI 繁中双字节角色名字池（酒馆/水手/冒险人物等生成角色用名）。
每记录 26 B：开头为双字节角色名（00 终止），余为填充/字段。

输出：tables/sea2_name_table.json（96 条：index + 中文名 + 原始 hex）。

用法：python tools/extract_name_table.py
"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME = Path("E:/Games/大航海时代2/sea2")
TABLES = ROOT / "tables"
CHARMAP = TABLES / "koei_cht_reconstructed.json"
NAME_TBL = GAME / "NAME.TBL"
REC_LEN = 26


def main() -> None:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    try:
        cm = json.loads(CHARMAP.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        raise ValueError(f"无法读取码表 {CHARMAP}: {e}") from e
    data = NAME_TBL.read_bytes()
    if len(data) % REC_LEN != 0:
        raise ValueError(f"NAME.TBL 大小 {len(data)} 不是 {REC_LEN} 的倍数")
    nrec = len(data) // REC_LEN
    records = []
    unknown = set()
    for i in range(nrec):
        rec = data[i * REC_LEN:(i + 1) * REC_LEN]
        name_chars = []
        for j in range(0, REC_LEN - 1, 2):
            code = rec[j] << 8 | rec[j + 1]
            if code == 0:
                break
            h = f"{code:04x}"
            if h in cm:
                name_chars.append(cm[h])
            else:
                name_chars.append(f"<{h}>")
                unknown.add(h)
        records.append({"index": i, "name": "".join(name_chars), "hex": rec.hex()})
    out = {
        "source": "sea2/NAME.TBL",
        "format": f"{nrec} 记录 × {REC_LEN} B；每记录开头双字节角色名（00 终止）",
        "count": nrec,
        "note": "角色名字池（生成角色用名，96 条）；经核对首 6 条（阿方索/卡洛斯/吉爾/佩羅蒂/岡薩羅/羅德利）并非六主角（六主角为约翰·法雷尔/卡特琳娜·艾兰茨/奥托·斯宾诺拉/恩斯特·洛佩斯/皮耶德·康迪/阿里·维扎斯，均不在本表），仅为名字池起始项。",
        "unknown_codes": sorted(unknown),
        "records": records,
    }
    (TABLES / "sea2_name_table.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"NAME.TBL → {nrec} 条角色名 → tables/sea2_name_table.json")
    if unknown:
        print(f"未收录码位: {sorted(unknown)}")
    print("前 6 条:", " ".join(r["name"] for r in records[:6]))


if __name__ == "__main__":
    main()