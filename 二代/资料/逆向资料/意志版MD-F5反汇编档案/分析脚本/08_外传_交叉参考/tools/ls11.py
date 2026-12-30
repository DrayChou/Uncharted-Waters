"""KOEI LS10/LS11 (and Ls12) archive decoder — for 大航海时代2外传 (Win95).

Format (all big-endian), per uncharted-waters-2-research:
  0x000  magic "LS10"/"LS11" (also "Ls12"), then 12 zero bytes
  0x010  256-byte table: literal code n -> byte table[n]
  0x110  12-byte entries (compressedSize, size, offset), ended by compressedSize==0

Bitstream per entry (MSB-first):
  code(): m=1; while bit(): m++; read m bits -> v; return v + (1<<m) - 2
  v < 256            -> literal table[v]
  v >= 256           -> distance = v-256; length = code()+3; copy back-reference
"""
import os
import sys

TABLE_OFF = 0x10
ENTRIES_OFF = 0x110
MIN_MATCH = 3


class BitReader:
    __slots__ = ("d", "p")

    def __init__(self, d, pos=0):
        self.d = d
        self.p = pos

    def bit(self):
        b = (self.d[self.p >> 3] >> (7 - (self.p & 7))) & 1
        self.p += 1
        return b

    def code(self):
        m = 1
        while self.bit():
            m += 1
            if m > 20:
                raise ValueError("runaway gamma code")
        v = 0
        for _ in range(m):
            v = (v << 1) | self.bit()
        return v + (1 << m) - 2


def decode_stream(data, start, size, table):
    out = bytearray(size)
    br = BitReader(data, start * 8)
    o = 0
    while o < size:
        v = br.code()
        if v < 256:
            out[o] = table[v]
            o += 1
        else:
            dist = v - 256
            length = br.code() + MIN_MATCH
            if dist == 0 or dist > o:
                raise ValueError(f"bad distance {dist} at out {o}")
            src = o - dist
            for i in range(length):
                if o >= size:
                    break
                out[o] = out[src]
                o += 1
                src += 1
    return bytes(out)


def read_archive(data):
    magic = data[:4].decode("latin1")
    if not (magic.startswith("LS") or magic.startswith("Ls")):
        raise ValueError(f"not an LS archive: {magic!r}")
    table = data[TABLE_OFF:TABLE_OFF + 256]
    entries = []
    p = ENTRIES_OFF
    while p + 12 <= len(data):
        comp = int.from_bytes(data[p:p + 4], "big")
        if comp == 0:
            break
        size = int.from_bytes(data[p + 4:p + 8], "big")
        off = int.from_bytes(data[p + 8:p + 12], "big")
        entries.append((comp, size, off))
        p += 12
    return magic, table, entries


def decode_archive(path):
    data = open(path, "rb").read()
    magic, table, entries = read_archive(data)
    return magic, [(decode_stream(data, off, size, table)) for _, size, off in entries]


if __name__ == "__main__":
    game_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_dir = os.path.join(game_dir, "_拆包", "ls11")
    os.makedirs(out_dir, exist_ok=True)
    targets = sys.argv[1:] or [
        "CHAR.LZW", "IAE1.LZW", "IAE2.LZW", "IAE3.LZW", "IAE4.LZW",
        "IAE5.LZW", "IAE6.LZW", "IAP1.LZW", "IAP2.LZW", "KAO.LZW",
        "MONKAO.DAT", "PORTCHIP.LZW", "PORTMAP.LZW", "WORLDMAP.LZW",
        "DATA1.LZW", "WAVES.K2",
    ]
    for name in targets:
        path = os.path.join(game_dir, name)
        if not os.path.exists(path):
            print(f"{name}: MISSING")
            continue
        try:
            magic, members = decode_archive(path)
        except Exception as e:
            print(f"{name}: FAIL {type(e).__name__}: {e}")
            continue
        sub = os.path.join(out_dir, name.split(".")[0])
        os.makedirs(sub, exist_ok=True)
        total = sum(len(m) for m in members)
        print(f"{name}: {magic} {len(members)} members, {total} bytes total")
        for i, m in enumerate(members):
            with open(os.path.join(sub, f"{i:03d}.bin"), "wb") as f:
                f.write(m)
        # show first member head for identification
        if members:
            head = members[0][:24].hex(" ")
            print(f"   [0] {len(members[0])} bytes: {head}")
