#!/usr/bin/env python3
"""SNDT 剧本脚本反编译器（大航海时代外传 Win95 版）。

基于 sea2 (DOS 版大航海时代2) 的 opcode 研究成果移植：
  确认:   0x0c len2 show_text(text_id)   0xf2 len1 end_subscript
  motif:  0xc0 len2 dialogue_selector    0xcc len3 actor/state slot
          0xc8 len3 motif_text_id        0xc7 len1 separator/commit
  控制候选: 0xad len4  0xac len4  0xfe len3  0x8c len5
          0xdc len4  0x2c len3  0xf8 len1  0xf9 len3  0xfb len2

用法: python sndt_disasm.py [game_dir] [out_dir]
输出: sndt_disasm.json (完整指令清单) + sndt_disasm.md (可读清单) + scenario_flow.md (剧本流)
"""
from __future__ import annotations
import io, json, struct, sys
from pathlib import Path

# opcode -> (length, name). length 含操作码字节本身。
OPS = {
    0x0c: (2, 'show_text'),
    0xf2: (1, 'end_subscript'),
    0xc0: (2, 'sel'),        # dialogue selector
    0xcc: (3, 'actor'),      # actor/state slot
    0xc8: (3, 'text_id'),    # motif text id
    0xc7: (1, 'commit'),     # separator / end-record
    # control-edge candidates (lower confidence)
    0xad: (4, 'branch_ad'),
    0xac: (4, 'branch_ac'),
    0xfe: (3, 'ctrl_fe'),
    0x8c: (5, 'branch_8c'),
    0xdc: (4, 'cond_dc'),
    0x2c: (3, 'pre_2c'),
    0xf8: (1, 'f8'),
    0xf9: (3, 'f9'),
    0xfb: (2, 'fb'),
}
# 高置信集合（确认 + motif），用于"安全"反汇编
SAFE = {0x0c, 0xf2, 0xc0, 0xcc, 0xc8, 0xc7}


def u16be(d, o): return struct.unpack_from('>H', d, o)[0]
def u32be(d, o): return struct.unpack_from('>I', d, o)[0]


def load_mes(fn):
    """BE u32 偏移索引 + GBK 字符串区。"""
    d = Path(fn).read_bytes()
    offs = []; pos = 0
    while pos + 4 <= len(d):
        v = u32be(d, pos); pos += 4
        if v > len(d): break
        offs.append(v)
    strs = []
    for i, o in enumerate(offs):
        end = offs[i + 1] if i + 1 < len(offs) else len(d)
        seg = d[o:end]
        if b'\x00' in seg: seg = seg.split(b'\x00')[0]
        try: strs.append(seg.decode('gbk'))
        except Exception: strs.append(seg.decode('gbk', errors='replace'))
    return strs


def parse_areas(d):
    """SNDT: 0x10 起 BE u32 chunk 表 (0xFFFFFFFF 结尾) -> chunk -> BE u16 sub 表 (0xFFFF 结尾) -> dispatch (0xFFFF 结尾) -> code。"""
    offs = []; pos = 0x10
    while pos + 4 <= len(d):
        v = u32be(d, pos); pos += 4
        if v == 0xFFFFFFFF: break
        offs.append(v)
    bounds = offs + [len(d)]
    areas = []
    for ci, (s, e) in enumerate(zip(bounds, bounds[1:])):
        subs = []; p = s
        while p + 2 <= e:
            v = u16be(d, p); p += 2
            if v == 0xFFFF: break
            subs.append(v)
        sub_abs = [s + rel for rel in subs] + [e]
        for si in range(len(subs)):
            ss, se = sub_abs[si], sub_abs[si + 1]
            p = ss; dispatch = []
            while p + 2 <= se:
                key = u16be(d, p)
                if key == 0xFFFF:
                    p += 2
                    if p + 2 <= se and u16be(d, p) == 0xFFFF: p += 2
                    break
                tgt = u16be(d, p + 2)
                dispatch.append({'key': key, 'tag': key >> 8, 'sel': key & 0xFF, 'target_rel': tgt})
                p += 4
            areas.append({'ci': ci, 'si': si, 'sub_start': ss, 'sub_end': se,
                          'code_start': p, 'code': d[p:se], 'dispatch': dispatch})
    return areas


def disasm(code, texts, use_control=False):
    pos = 0; insns = []; stats = {'known': 0, 'unknown': 0, 'text_refs': 0}
    n = len(code)
    while pos < n:
        op = code[pos]; ln, name = OPS.get(op, (1, None))
        if name is not None and (use_control or op in SAFE):
            if pos + ln > n:  # 越界，按单字节处理
                insns.append({'off': pos, 'bytes': f'{op:02x}', 'op': 'db', 'args': [op]})
                stats['unknown'] += 1; pos += 1; continue
            body = code[pos:pos + ln]
            args = []
            if op == 0x0c:
                tid = body[1]; args = [tid]
                stats['text_refs'] += 1
            elif op in (0xcc, 0xc8):
                args = [(body[1] << 8) | body[2]]
            elif op == 0xc0:
                args = [body[1]]
            elif op in (0xad, 0xac):
                args = [(body[1] << 8) | body[2]]
            elif op == 0xfe:
                args = [(body[1] << 8) | body[2]]
            elif op == 0x8c:
                args = [(body[1] << 8) | body[2]]
            elif op == 0xdc:
                args = [(body[1] << 8) | body[2]]
            elif op == 0x2c:
                args = [(body[1] << 8) | body[2]]
            elif op == 0xf9:
                args = [(body[1] << 8) | body[2]]
            elif op == 0xfb:
                args = [body[1]]
            ins = {'off': pos, 'bytes': body.hex(' '), 'op': name, 'args': args}
            if op == 0x0c and args[0] < len(texts):
                ins['text'] = texts[args[0]]
            elif op == 0xc8:
                # motif text id: 全 16 位值即文本索引（高 ID 由 hi 字节编码）
                tid = args[0]
                if tid < len(texts): ins['text'] = texts[tid]
            insns.append(ins); stats['known'] += 1; pos += ln
        else:
            insns.append({'off': pos, 'bytes': f'{op:02x}', 'op': 'db', 'args': [op]})
            stats['unknown'] += 1; pos += 1
    return insns, stats


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    game = Path(sys.argv[1] if len(sys.argv) > 1 else '.')
    out = Path(sys.argv[2] if len(sys.argv) > 2 else game / '_拆包')
    out.mkdir(parents=True, exist_ok=True)
    result = {'schema': 'sndt_disasm_v1', 'files': []}
    md = ['# SNDT 剧本脚本反汇编', '',
          'opcode: 0x0c=show_text 0xf2=end 0xc0=sel 0xcc=actor 0xc8=text_id 0xc7=commit',
          '控制候选: 0xad/ac/fe/8c/dc/2c/f8/f9/fb（低置信）', '']
    flow = ['# 剧本流视图（show_text 序列）', '']
    for snr in (0, 1, 2):
        dat = game / f'SNR{snr}.DAT'
        mes = game / f'SNR{snr}.MES'
        if not dat.exists(): continue
        texts = load_mes(mes) if mes.exists() else []
        areas = parse_areas(dat.read_bytes())
        file_out = {'id': f'SNR{snr}', 'text_count': len(texts), 'areas': []}
        md.append(f'## SNR{snr}.DAT  ({len(areas)} areas, {len(texts)} texts)')
        flow.append(f'## SNR{snr}')
        tot_known = tot_unknown = tot_refs = 0
        for a in areas:
            insns, st = disasm(a['code'], texts, use_control=True)
            tot_known += st['known']; tot_unknown += st['unknown']; tot_refs += st['text_refs']
            file_out['areas'].append({'chunk': a['ci'], 'sub': a['si'],
                                      'code_start': a['code_start'], 'code_len': len(a['code']),
                                      'dispatch': a['dispatch'], 'stats': st, 'insns': insns})
        pct = 100 * tot_known / (tot_known + tot_unknown) if (tot_known + tot_unknown) else 0
        md.append(f'- known={tot_known} unknown={tot_unknown} text_refs={tot_refs} 覆盖率={pct:.1f}%')
        result['files'].append(file_out)
        # 剧本流：每个 area 的 show_text 序列
        flow.append(f'### SNR{snr} — {tot_refs} 条对白引用')
        shown = 0
        for a in file_out['areas']:
            seq = [i for i in a['insns'] if i['op'] == 'show_text']
            if not seq: continue
            flow.append(f'**chunk{a["chunk"]}.sub{a["sub"]}** ({len(seq)} 条):')
            for i in seq[:12]:
                t = i.get('text', '').replace('\n', ' / ')[:60]
                flow.append(f'- [{i["args"][0]}] {t}')
                shown += 1
            if len(seq) > 12: flow.append(f'- … 共 {len(seq)} 条')
        flow.append('')
    # 对话重建：把 motif (c0 sel + cc actor + c8 text + c7) 渲染成可读对话
    dialog = ['# SNDT 剧本对话重建', '',
              '每行 = 一个 motif：[选择器→演员] 文本。选择器 1/2 交替表示 NPC/玩家应答。', '']
    for file_out in result['files']:
        dialog.append(f"## {file_out['id']}")
        n_lines = 0
        for a in file_out['areas']:
            last_sel = None; last_actor = None
            lines = []
            for i in a['insns']:
                if i['op'] == 'sel':
                    last_sel = i['args'][0]
                elif i['op'] == 'actor':
                    last_actor = i['args'][0]
                elif i['op'] == 'text_id' and 'text' in i:
                    lines.append((last_sel, last_actor, i['text']))
                elif i['op'] == 'show_text' and 'text' in i:
                    lines.append((None, None, i['text']))
            if lines:
                dialog.append(f"### chunk{a['chunk']}.sub{a['sub']} ({len(lines)} 句)")
                for sel, actor, text in lines[:40]:
                    tag = ''
                    if sel is not None and actor is not None:
                        tag = f'[sel{sel}→actor{actor}] '
                    elif actor is not None:
                        tag = f'[actor{actor}] '
                    dialog.append(f'- {tag}' + text.replace('\n', ' / ')[:70])
                if len(lines) > 40:
                    dialog.append(f'- … 共 {len(lines)} 句')
                n_lines += len(lines)
        dialog.append(f'*（{file_out["id"]} 共重建 {n_lines} 句）*\n')
    (out / 'sndt_disasm.json').write_text(json.dumps(result, ensure_ascii=False), encoding='utf-8')
    (out / 'sndt_disasm.md').write_text('\n'.join(md), encoding='utf-8')
    (out / 'scenario_flow.md').write_text('\n'.join(flow), encoding='utf-8')
    (out / 'sndt_dialog.md').write_text('\n'.join(dialog), encoding='utf-8')
    print(f'Wrote {out}/sndt_disasm.json, sndt_disasm.md, scenario_flow.md, sndt_dialog.md')


if __name__ == '__main__':
    main()