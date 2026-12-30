#!/usr/bin/env python3
"""从 END.EXE / OPEN.EXE 提取叙事文本块 → text/exe_texts.json。

EXE 内的叙事文本是若干 NUL 结尾字符串（可能内嵌 0x0A 换行）。本脚本按
人工核对的块范围切出字节，按 0x00 分段，用重建码表（decode_all_text.decode）
解码，并过滤机器码/控制序列段（含 ESC <1b>、"(Err="、"File Not"、纯控制字符、
全角空格等），只保留叙事文本（含 CJK 汉字，或含 >=3 字母的可见英文词）。

块范围为人工核对的常量（见 EXE_BLOCKS）。机器码过滤规则使输出比早期手工会
本更干净：去除了块首的 garbled "(Err=%d)"/"File Not %s" 等 6 行机器码。

用法: python tools/extract_exe_texts.py
"""
import io
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GAME = Path(r"E:/Games/大航海时代2/sea2")
OUT = REPO / "text" / "exe_texts.json"

sys.path.insert(0, str(Path(__file__).resolve().parent))
from decode_all_text import decode  # noqa: E402

# 人工核对的文本块范围 (start, end)，单位 = 文件内偏移。
EXE_BLOCKS = {
    "END.EXE": [(0x9040, 0x9220), (0x94D2, 0x9DA0), (0x9E18, 0xAA70)],
    "OPEN.EXE": [(0xA719, 0xAB30)],
}

_CJK = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf]")


def _is_machine(s: str) -> bool:
    """判断一段解码文本是否为机器码/控制序列/分隔符（应过滤）。"""
    if _CJK.search(s):
        return False  # 含汉字 → 叙事文本（即便带 ESC 颜色前缀也保留）
    if re.search(r"(Err=|File Not)", s):
        return True
    if re.search(r"[A-Za-z]{3,}", s) and not s.strip().startswith("<1b>"):
        return False  # 含 >=3 字母的可见英文词且非 ESC 前缀 → 保留
    return True  # 空/纯控制/全角空格/省略号分隔 → 过滤


def extract_block(data: bytes, start: int, end: int):
    """切出 [start,end)，按 0x00 分段解码，过滤机器码，返回行列表。"""
    lines = []
    for seg in data[start:end].split(b"\x00"):
        txt = decode(seg)
        if not _is_machine(txt):
            lines.append(txt)
    return lines


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    result = {}
    for fn, ranges in EXE_BLOCKS.items():
        data = (GAME / fn).read_bytes()
        blocks = []
        for start, end in ranges:
            lines = extract_block(data, start, end)
            blocks.append({"range": [f"0x{start:x}", f"0x{end:x}"], "lines": lines})
            print(f"[ok] {fn} 0x{start:x}-0x{end:x}: {len(lines)} 行")
        result[fn] = blocks
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[ok] 写入 {OUT}")


if __name__ == "__main__":
    main()
