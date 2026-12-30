#!/usr/bin/env python3
"""用重建码表解码《大航海时代2》(DOS 繁中版) 全部文本文件 → JSON。
编码方案：2 字节大端 KOEI 私有码，查 KoeiCht 表 → 繁体中文（GBK）；
ASCII 直通（%s/%d 等格式化符保留），0x0A → \n，0x00 结尾，
未收录码位按单字节回退为 <xx>（与原解码器 decode_text.py 行为一致）。
"""
import io
import json
import struct
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

GAME = Path(r"E:/Games/大航海时代2/sea2")
OUT = Path(r"E:/Games/大航海时代2_extracted/text")
CM = {int(k, 16): v for k, v in
      json.loads(Path(r"E:/Games/大航海时代2_extracted/tables/koei_cht_reconstructed.json")
                 .read_text(encoding="utf-8")).items()}


def decode(data):
    """段字节 → 解码文本（含未收录码 <xx> 回退）"""
    out, i, n = [], 0, len(data)
    while i < n:
        c = data[i]
        if c == 0:
            break
        if c < 0x80:
            if c == 0x0A:
                out.append("\\n")
            elif 32 <= c < 127:
                out.append(chr(c))
            else:
                out.append(f"<{c:02x}>")
            i += 1
            continue
        if i + 1 < n:
            code = (c << 8) | data[i + 1]
            ch = CM.get(code)
            if ch is not None:
                out.append(ch)
                i += 2
                continue
        if 32 <= c < 127:
            out.append(chr(c))
        elif c == 0x0A:
            out.append("\\n")
        else:
            out.append(f"<{c:02x}>")
        i += 1
    return "".join(out)


def segs_offset_table(d, width):
    n = struct.unpack_from(">H" if width == 2 else ">I", d, 0)[0] // width
    fmt = ">H" if width == 2 else ">I"
    offs = [struct.unpack_from(fmt, d, i * width)[0] for i in range(n)]
    return [d[offs[i]:(offs[i + 1] if i + 1 < n else len(d))] for i in range(n)]


def segs_nul(d):
    return [s for s in d.split(b"\x00") if s]


def dump(fn_key, segs, name, extra=None):
    entries = []
    for i, s in enumerate(segs):
        e = {"id": i, "text": decode(s), "raw_hex": s.hex()}
        if extra:
            e.update(extra(i, s))
        entries.append(e)
    payload = {"source": f"sea2/{fn_key}", "count": len(entries), "entries": entries}
    p = OUT / f"{name}.json"
    p.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    unk = sum(1 for e in entries if "<" in e["text"] and any(
        f"<{b:02x}>" in e["text"] for b in range(0x80, 0x100)))
    print(f"{name}: {len(entries)} 条" + (f"（含未知码回退 {unk} 条）" if unk else ""))
    return entries


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # u16 偏移表
    dump("MESSAGE.DAT", segs_offset_table((GAME / "MESSAGE.DAT").read_bytes(), 2), "messages")
    dump("MENU.DAT", segs_offset_table((GAME / "MENU.DAT").read_bytes(), 2), "menu")
    # u32 偏移表
    for i in range(7):
        dump(f"SNR{i}.MES", segs_offset_table((GAME / f"SNR{i}.MES").read_bytes(), 4), f"snr{i}")
    # NAME.TBL 13 字节定长
    dump("NAME.TBL", [ (GAME/"NAME.TBL").read_bytes()[i*13:(i+1)*13]
                       for i in range(len((GAME/"NAME.TBL").read_bytes())//13) ], "names")
    # NUL 分段
    dump("COLONY.DAT", segs_nul((GAME / "COLONY.DAT").read_bytes()), "colony")
    dump("ITEM.MES", segs_nul((GAME / "ITEM.MES").read_bytes()), "items")


if __name__ == "__main__":
    main()