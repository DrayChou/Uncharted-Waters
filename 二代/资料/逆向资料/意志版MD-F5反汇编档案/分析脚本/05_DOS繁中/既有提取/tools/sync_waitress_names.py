#!/usr/bin/env python3
"""从 MAIN.EXE 女侍名表 + 最新重建码表 重新解码全部女侍中文名, 并同步刷新
sea2_waitresses.json / sea2_portrait_map.json / sea2_imported/characters.json。

背景: 码表新增 92a4=乃 (Layla 首字, 三重验证) 后, 下游 JSON 需同步。
本脚本以 MAIN.EXE 名表字节为权威源 (offset 指向名字起始, 至 0x00 结束),
用 koei_cht_reconstructed.json 解码, 避免手改 JSON 造成不一致。

编码: >=0x80 起 2 字节大端码查表; <0x80 ASCII 直通; 未知码 -> <xxxx> 占位。
"""
import io
import json
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

ROOT = Path(r"E:/Games/大航海时代2_extracted")
GAME = Path(r"E:/Games/大航海时代2/sea2")
EXE = GAME / "MAIN.EXE"

CM = {int(k, 16): v for k, v in
      json.loads((ROOT / "tables" / "koei_cht_reconstructed.json").read_text(encoding="utf-8")).items()}


def decode_name(data, start):
    """从 start 解码名字字节至 0x00; 返回 (text, unknown_codes)。"""
    out, unk, i = [], [], start
    n = len(data)
    while i < n:
        c = data[i]
        if c == 0:
            break
        if c < 0x80:
            out.append(chr(c) if 32 <= c < 127 else f"<{c:02x}>")
            i += 1
            continue
        if i + 1 < n:
            code = (c << 8) | data[i + 1]
            ch = CM.get(code)
            if ch is not None:
                out.append(ch)
                i += 2
                continue
            unk.append(f"{code:04x}")
            out.append(f"[{code:04x}?]")
            i += 2
            continue
        i += 1
    return "".join(out), unk


def main():
    exe = EXE.read_bytes()
    wp = ROOT / "tables" / "sea2_waitresses.json"
    d = json.loads(wp.read_text(encoding="utf-8"))

    changes = []
    missing = {}
    for r in d["records"]:
        off = int(r["offset"], 16) if isinstance(r["offset"], str) else r["offset"]
        new_name, unk = decode_name(exe, off)
        old_name = r["name_zh"]
        if new_name != old_name:
            changes.append((r["kao"], r["name_en"], old_name, new_name))
        r["name_zh"] = new_name
        r["has_missing_char"] = bool(unk)
        for u in unk:
            missing.setdefault(u, []).append(r["kao"])

    # missing_codes: 保留原有描述语义, 仅保留仍存在的码
    old_missing = d.get("missing_codes", {})
    new_missing = {}
    desc_map = {"92a4": "Layla 首字", "b9d7": "Lupe/Rukia 尾字"}
    for code in sorted(missing):
        new_missing[code] = desc_map.get(code, f"KAO {','.join(map(str, missing[code]))}")
    d["missing_codes"] = new_missing

    complete = sum(1 for r in d["records"] if not r["has_missing_char"])
    d["note"] = (
        "大航海时代2 sea2 繁中版 女侍 waitress 名表 (30 条). 源: MAIN.EXE 0x3ff2e 起. "
        "记录锚定用 EN (port,favor,flag) 三元组唯一匹配验证 (30/30 唯一). "
        "KAO 头像=0x61+id (97-126). 9f30=莉 已据 Lillian 重叠码[9f30][9f30]安=莉莉安 / "
        "Natasha 娜塔[9f30]=娜塔莉 推断入表 (WAITRESS_INFERRED). "
        "92a4=乃 已据 Layla(Alexandria)[92a4]麗=乃麗 三重验证入表 (笔画块+seicing.com+新浪博客攻略), "
        f"Layla 转完整. {complete}/30 完整, 余 {30 - complete} 条含缺字码 "
        f"({', '.join(new_missing)} 仅存于女侍名表+KOUKAI2 存档, 主文本零出现, 本地无源可补)."
    )
    wp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"sea2_waitresses.json 已刷新: {complete}/30 完整, missing_codes={new_missing}")
    for kao, en, old, new in changes:
        print(f"  KAO{kao} ({en}): {old} -> {new}")

    # 同步 portrait_map
    pmp = ROOT / "tables" / "sea2_portrait_map.json"
    pm = json.loads(pmp.read_text(encoding="utf-8"))
    wmap = {r["kao"]: r["name_zh"] for r in d["records"]}
    pm_changes = []
    for c in pm["characters"]:
        if c.get("type") == "waitress" and c.get("kao") in wmap:
            old = c["name_zh"]
            new = wmap[c["kao"]]
            if old != new:
                pm_changes.append((c["kao"], old, new))
                c["name_zh"] = new
    pmp.write_text(json.dumps(pm, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"sea2_portrait_map.json 已刷新: {len(pm_changes)} 处变更")
    for kao, old, new in pm_changes:
        print(f"  KAO{kao}: {old} -> {new}")

    # 同步 characters.json
    cp = ROOT / "tables" / "sea2_imported" / "characters.json"
    ch = json.loads(cp.read_text(encoding="utf-8"))
    ch_changes = []
    for c in ch["characters"]:
        if c.get("type") == "waitress" and c.get("portrait_id") in wmap:
            old = c["name_zh"]
            new = wmap[c["portrait_id"]]
            if old != new:
                ch_changes.append((c["portrait_id"], old, new))
                c["name_zh"] = new
    cp.write_text(json.dumps(ch, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"characters.json 已刷新: {len(ch_changes)} 处变更")
    for pid, old, new in ch_changes:
        print(f"  KAO{pid}: {old} -> {new}")


if __name__ == "__main__":
    main()