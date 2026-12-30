#!/usr/bin/env python3
"""从 docs/解出的游戏文本.md + 原始游戏文件 数据驱动重建 KOEI 2字节码 → 繁体中文 字符表。

原理：md 文档是原解码器（持 KoeiCht.txt）的完整输出（ground truth）。
把每条消息的原始字节流与解码文本逐 token 对齐：
  - 原始字节 <0x80 → ASCII/控制（单字节），对应解码文本中的同字符/\\n/<xx>
  - 原始字节 >=0x80 → 2 字节大端码，对应解码文本中 1 个字符
由此收集 码位→字符 映射，冲突取多数，最后回读验证。
"""
import io
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

GAME = Path(r"E:/Games/大航海时代2/sea2")
MD = Path(r"C:/Users/dray/AppData/Local/Temp/ugw2/sea2/docs/解出的游戏文本.md")
OUT = Path(r"E:/Games/大航海时代2_extracted")

# ---------- 1. 解析 md 文档 ----------
SECTIONS = {
    "MESSAGE.DAT": ("Message.dat", 2),
    "MENU.DAT": ("Menu.dat", 2),
    "SNR0.MES": ("Snr0.mes", 4),
    "SNR1.MES": ("Snr1.mes", 4),
    "SNR2.MES": ("Snr2.mes", 4),
    "SNR3.MES": ("Snr3.mes", 4),
    "SNR4.MES": ("Snr4.mes", 4),
    "SNR5.MES": ("Snr5.mes", 4),
    "SNR6.MES": ("Snr6.mes", 4),
    "NAME.TBL": ("Name.tbl", None),
    "COLONY.DAT": ("Colony.dat", None),
    "ITEM.MES": ("Item.mes", None),
}

def parse_md():
    text = MD.read_text(encoding="utf-8")
    result = {}
    cur_key = None
    cur = []
    entry_re = re.compile(r"^(\d+)\.\s?(.*)$")
    for line in text.splitlines():
        m = re.match(r"^## (\S+)", line)
        if m:
            if cur_key:
                result[cur_key] = cur
            cur_key = m.group(1)
            cur = []
            continue
        if cur_key is None:
            continue
        m2 = entry_re.match(line)
        if m2:
            cur.append((int(m2.group(1)), m2.group(2)))
    if cur_key:
        result[cur_key] = cur
    # 映射 md 节名 → 游戏文件名
    out = {}
    for fn, (mdname, _) in SECTIONS.items():
        out[fn] = result.get(mdname)
    return out

# ---------- 2. 解析原始文件为段列表 ----------
def segs_offset_table(d, width):
    first = struct.unpack_from(">H" if width == 2 else ">I", d, 0)[0]
    n = first // width
    fmt = ">H" if width == 2 else ">I"
    offs = [struct.unpack_from(fmt, d, i * width)[0] for i in range(n)]
    segs = []
    for i in range(n):
        end = offs[i + 1] if i + 1 < n else len(d)
        seg = d[offs[i]:end]
        segs.append(seg)
    return segs

def segs_nul(d):
    return [s for s in d.split(b"\x00") if s]

def segs_fixed(d, stride):
    return [d[i:i + stride] for i in range(0, len(d), stride)]

def load_raw_segs():
    segs = {}
    for fn, (_, width) in SECTIONS.items():
        d = (GAME / fn).read_bytes()
        if width:
            segs[fn] = segs_offset_table(d, width)
        elif fn == "NAME.TBL":
            segs[fn] = segs_fixed(d, 13)
        else:
            s = segs_nul(d)
            if fn == "COLONY.DAT":
                # md 文档跳过了唯一的纯空白段（索引 173，10 个空格），
                # 跳过它后段数 200 与 md 一致
                s = [x for x in s if not all(b == 0x20 for b in x)]
            segs[fn] = s
    return segs

# ---------- 3. token 化 ----------
def raw_tokens(seg):
    """原始字节 → token 列表: ('ascii', ch) / ('nl',) / ('ctrl', byte) / ('code', value)"""
    toks = []
    i = 0
    n = len(seg)
    while i < n:
        c = seg[i]
        if c == 0:
            break
        if c < 0x80:
            if c == 0x0A:
                toks.append(("nl",))
            elif 32 <= c < 127:
                toks.append(("ascii", chr(c)))
            else:
                toks.append(("ctrl", c))
            i += 1
        else:
            if i + 1 < n:
                toks.append(("code", (c << 8) | seg[i + 1]))
                i += 2
            else:
                toks.append(("ctrl", c))
                i += 1
    return toks

def md_tokens(s):
    """md 解码文本 → token 列表（与 raw_tokens 对应）"""
    toks = []
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch == "\\" and i + 1 < n and s[i + 1] == "n":
            toks.append(("nl",))
            i += 2
        elif ch == "<":
            m = re.match(r"^<([0-9a-fA-F]{2})>", s[i:])
            if m:
                toks.append(("ctrl", int(m.group(1), 16)))
                i += 4
            else:
                toks.append(("ascii", ch))
                i += 1
        else:
            toks.append(("char", ch))
            i += 1
    return toks

# ---------- 4. 对齐 + 建表 ----------
# 从 ports_projected.json（攻略港名，简繁对应）推断的码位：
# 仅出现于 MAIN.EXE 港口表、未出现于对齐文本 corpus 的码。
# 每条均有攻略港名交叉验证（a9e5=錫 在 record 11/83 两处一致）。
GUIDE_INFERRED = {
    0xA9E5: "錫",  # 锡腊庫扎 / 锡兰
    0x92DA: "干",  # 干地亚
    0x998A: "林",  # 都柏林
    0xA1F7: "云",  # 开云
    0x9983: "柯",  # 柯钦
    0xA0A2: "欽",  # 柯钦
    0x9FF7: "巽",  # 巽他
    0x949D: "州",  # 泉州
    0xA944: "澳",  # 澳门
}

# 第二批: 大航海时代2外传 DATA1 船名/港名表确证 (2026-12-23)
# 外传 25 船名与二代 23/25 完全一致, 剩余 2 船按位置对应;
# 外传 130 港名 (DATA1 part_0015 Shift-JIS) 与二代港名按 record 对齐.
WAIGUAN_INFERRED = {
    0xA863: "輪",  # 大型?船 → 大型輪船 (外传 ship idx15 "大型轮船")
    0x99B8: "炮",  # 威尼斯?艦 → 威尼斯炮艦 (外传 ship idx19 "威尼斯炮舰")
    0x9C9C: "斯",  # 莫爾?比 → 莫爾斯比 (外传 port "モレスビー" = Port Moresby)
    0xA482: "頓",  # 惠靈? → 惠靈頓 (Wellington 标准译名; 外传同槽位为.nz港口)
    0x9873: "邱",  # ?吉爾 → 邱吉爾 (SDATA.DAT idx123 简中"邱吉尔"; チャーチル=Churchill)
    # --- SDATA.DAT 简中港名交叉验证 (与 port_locations_corrected.json 同源, 130 港 1:1) ---
    0x9B30: "森",  # 狄克? → 狄克森 (SDATA idx105 "迪克森" 666,60 = Dixon)
    0x96F6: "季",  # ?? → 季隆 (SDATA idx111 "季隆" 1028,884)
    0xAAD4: "隆",  # ?? → 季隆 (SDATA idx111)
    0x989B: "俄",  # 卡亚? → 卡亚俄 (SDATA idx124 "卡亚俄" 1834,724 = Callao)
}
# 全部未知港码位已解: 9b30=森 96f6=季 aad4=隆 989b=俄 (SDATA.DAT 简中交叉验证)

# 第三批: 物品名表 (DATA1.LZW 成员15) 英文物品名交叉验证 (2026-12-22)
# 依据: sea2_item_table.json + EN_NAMES (extract_kao_dos.py) + ITEM.MES 描述
ITEM_INFERRED = {
    0x9CF5: "偃",  # 青龍?月刀 → 青龍偃月刀 (攻略代码表 0B "青龙偃月刀"; EN[11] "Blue Crescent")
    0xA935: "氅",  # 貂皮大?/天鵝絨大? → 貂皮大氅/天鵝絨大氅 (攻略代码表 36/3A; 纠正先前误推的"衣")
    0x94B7: "朵",  # COLONY rec195 耳?奇大 → 耳朵奇大 (md 文档解码佐证; 发现物描述)
    0x9984: "柄",  # 長?劍 → 長柄劍 (攻略代码表 0D "长柄剑" 攻击力A; EN[13] "Basterd Sword")
    0xA69B: "鳳",  # ?羽團扇 → 鳳羽團扇 (攻略代码表 38 "凤羽团扇"; EN[56] "Peacock Fan"; JP "孔雀の羽の扇")
}
# 物品名残码已全部解决 (9cf5=偃 a935=氅 9984=柄 a69b=鳳, 百度百科/乐游网/游戏港口攻略代码表交叉验证)
# 范围符号: 0x81C3 (COLONY rec195 "5?10公尺高" = 5〜10米; 疑为〜/至, 仅一处真文本, 未确认确切字形)

# 第四批: 酒馆女侍名表 (MAIN.EXE 0x3ff2e) 语义+结构推断 (2026-12-24)
# 依据: Lillian 记录 name 为重叠码 [9f30][9f30]安 → 莉莉安 (Lillian 标准译名, 重叠+安 结构); 
#       Natasha 记录 娜塔[9f30] → 娜塔莉 (与 莉 一致); 莉 此前未收录码表 (无冲突);
#       9f30 邻接 9f32=荷 (艹部), 莉=艹+利 同部首, 符码表部首邻接规律;
#       9f30 主文本 (MESSAGE/SNR/COLONY) 零出现, 仅女侍名表 4 处 (Lillian×2/Natasha/Lupe)。
WAITRESS_INFERRED = {
    0x9F30: "莉",  # Lillian(×2)/Natasha/Lupe → 莉莉安/娜塔莉/阿美莉?
    0x92A4: "乃",  # Layla(Alexandria) [92a4]麗 → 乃麗。三重验证(2026-12-24):
                   #  ① 92a0-92fd 为笔画块, 92a4 位于 七(92a3)/了(92a6) 之间, 乃=2画 吻合;
                   #  ② seicing.com 女侍列表 Layla(Alexandria)=乃丽;
                   #  ③ 新浪博客攻略 酒場女"乃麗=亞力山卓(Alexandria)"=Layla, 与字节 [92a4]麗 完全对应。
}

# 第五批: END.EXE 结局叙事文本 (3 块: 0x9040-0x9220 / 0x94d2-0x9da0 / 0x9e18-0xaa70) 语境推断 (2026-12-24)
# 依据: END.EXE 真实文本仅 ~4.3KB (其余为 x86 机器码, 早期"254段/267未知码"计数多为代码区误报)。
#       在已解码叙事中按固定词语境推断 2 码; 均非 b9d7/92a4 (全文件扫描 b9d7 零命中)。
END_INFERRED = {
    0x97BB: "欣",  # 3 处固定词互证: 令我<97bb>慰=欣慰 / 她<97bb>然接受=欣然 / <97bb>喜萬分=欣喜; 欣 此前未收录。
    0x93B7: "史",  # 2 处"近代<93b7>"互证: 如果近代<93b7>是從全球… / 拉開了近代<93b7>的序幕 = 近代史; 史 此前未收录。
    0x9597: "孜",  # END.EXE 0x94d2 块: 「…而<95><97><95><97>不倦地繼續探索」=孜孜不倦（固定成语，孜×2，无其他候选）; 孜 此前未收录，95xx 块活跃（95e9=沉 等）。
    0xAB88: "邀",  # 跨文件互证: END.EXE 0x9e18「我<ab><88>請勞拉」+ OPEN.EXE 0xa719「梅爾卡特<ab><88>請」=邀請（两个不同可执行文件、两个不同语句）; 邀 此前未收录，abxx 块活跃（abf0=禮 等）。
}

def align_and_build():
    md_secs = parse_md()
    raw_secs = load_raw_segs()
    code_votes = defaultdict(Counter)   # code -> Counter(char)
    conflicts = []
    stats = Counter()
    seg_issues = []

    for fn in SECTIONS:
        md_list = md_secs.get(fn)
        raw_list = raw_secs.get(fn)
        if md_list is None:
            seg_issues.append(f"{fn}: md 节缺失")
            continue
        if raw_list is None:
            seg_issues.append(f"{fn}: 原始文件缺失")
            continue
        if len(md_list) != len(raw_list):
            seg_issues.append(f"{fn}: 段数不符 md={len(md_list)} raw={len(raw_list)}")
        for (idx, mds), seg in zip(md_list, raw_list):
            rt = raw_tokens(seg)
            mt = md_tokens(mds)
            if len(rt) != len(mt):
                seg_issues.append(f"{fn}[{idx}]: token 数不符 raw={len(rt)} md={len(mt)} :: {mds[:40]!r}")
                continue
            ok = True
            for rtok, mtok in zip(rt, mt):
                rk, rv = (rtok[0], rtok[1]) if len(rtok) > 1 else (rtok[0], None)
                mk, mv = (mtok[0], mtok[1]) if len(mtok) > 1 else (mtok[0], None)
                if rk == "code":
                    if mk != "char":
                        ok = False
                        break
                    code_votes[rv][mv] += 1
                elif rk in ("ascii", "nl", "ctrl"):
                    # md 侧应一致（ascii 字符/nl/ctrl 值）；字面 < 等在 md 侧为 ascii token
                    if rk == "ascii" and not (mk in ("char", "ascii") and mv == rv):
                        ok = False
                        break
                    if rk == "nl" and mk != "nl":
                        ok = False
                        break
                    if rk == "ctrl" and not (mk == "ctrl" and mv == rv):
                        ok = False
                        break
                else:
                    ok = False
                    break
            if not ok:
                seg_issues.append(f"{fn}[{idx}]: token 对齐失败 :: {mds[:40]!r}")
            else:
                stats["aligned"] += 1

    # 汇总
    charmap = {}
    for code, votes in code_votes.items():
        char, cnt = votes.most_common(1)[0]
        charmap[code] = char
        if len(votes) > 1:
            conflicts.append((code, dict(votes)))
    # 合并攻略/外传推断码位（不覆盖已有对齐结果）
    added = 0
    for code, ch in list(GUIDE_INFERRED.items()) + list(WAIGUAN_INFERRED.items()) + list(ITEM_INFERRED.items()) + list(WAITRESS_INFERRED.items()) + list(END_INFERRED.items()):
        if code not in charmap:
            charmap[code] = ch
            added += 1
    print(f"推断码位新增(攻略+外传): {added}")
    return charmap, conflicts, stats, seg_issues

# ---------- 5. 导出 + 验证 ----------
def decode_with_map(data, charmap, gbk2byte=None):
    """复现原 decode_text.py 的 decode_string 语义（含未收录码位的单字节回退）。
    data: 段字节；返回解码字符串。charmap: code(int) -> 字符"""
    # 字符 → 字节 反查（未收录字符跳过）
    out = []
    i = 0
    n = len(data)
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
            ch = charmap.get(code)
            if ch is not None:
                out.append(ch)
                i += 2
                continue
        # 回退：单字节
        if 32 <= c < 127:
            out.append(chr(c))
        elif c == 0x0A:
            out.append("\\n")
        else:
            out.append(f"<{c:02x}>")
        i += 1
    return "".join(out)

def export_and_validate():
    charmap, conflicts, stats, issues = align_and_build()
    md_secs = parse_md()
    raw_secs = load_raw_segs()

    # 导出 1: JSON 码表 code -> 字符
    out_json = OUT / "tables" / "koei_cht_reconstructed.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    import json
    payload = {
        "%04x" % k: v for k, v in sorted(charmap.items())
    }
    out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")

    # 导出 2: decode_text.py 兼容格式（列1=GBK原始字节hex 列2=码位hex）
    out_txt = OUT / "tables" / "KoeiCht_reconstructed.txt"
    lines = []
    skipped = []
    for code in sorted(charmap):
        ch = charmap[code]
        try:
            gb = ch.encode("gbk")
        except UnicodeEncodeError:
            skipped.append((code, ch))
            continue
        lines.append(f"{gb.hex()}\t{code:04x}")
    out_txt.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # 验证：用重建码表回读所有段，与 md 逐段对比
    total = matched = 0
    mism = []
    for fn in SECTIONS:
        md_list = md_secs.get(fn) or []
        raw_list = raw_secs.get(fn) or []
        # 与 builder 同样的过滤（COLONY 跳过纯空白段）
        if len(md_list) != len(raw_list):
            mism.append(f"{fn}: 段数不符 md={len(md_list)} raw={len(raw_list)}")
        for (idx, mds), seg in zip(md_list, raw_list):
            total += 1
            dec = decode_with_map(seg, charmap)
            if dec == mds:
                matched += 1
            else:
                mism.append(f"{fn}[{idx}]:\n  md : {mds[:60]!r}\n  重建: {dec[:60]!r}")
    print(f"码表: {len(charmap)} 码位（GBK 不可编码跳过 {len(skipped)}）")
    print(f"回读验证: {matched}/{total} 段与 md 完全一致")
    print(f"不一致: {len(mism)}")
    for m in mism[:12]:
        print(" ", m)
    if skipped:
        print("GBK 不可编码码位:", [("%04x" % c, ch) for c, ch in skipped[:20]])
    return charmap

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--export":
        export_and_validate()
    else:
        charmap, conflicts, stats, issues = align_and_build()
        print(f"对齐成功段: {stats['aligned']}")
        print(f"独立码位: {len(charmap)}")
        print(f"冲突码位: {len(conflicts)}")
        print(f"段问题: {len(issues)}")
        for s in issues[:20]:
            print("  ISSUE:", s)
        for code, votes in conflicts[:10]:
            print("  CONFLICT: %04x -> %s" % (code, votes))