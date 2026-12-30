#!/usr/bin/env python3
"""Decode NPK016 graphics chunks (GRAPH.DAT / GRAPH2.DAT).

Reconstructed from koukaigd.exe function 0x453477 (i386 LZSS variant).
Header (0x30 bytes):
  0x00 "NPK016" / "NPK16\0"; 0x06 u16 = 4
  0x08 u16 canvas_w, 0x0A u16 canvas_h
  0x0C u16 rect_w,   0x0E u16 rect_h
  0x10 16 x u16 RGB444 palette
  0x30 compressed pixel payload

Payload token control bits are LSB-first per control byte.
  bit=1: backreference. read b:
         length=(b&0x1f)+1 groups (4 pixels each)
         dist=((b>>3)&0x0c)+4 bytes
         if b&0x80: dist *= rect_w//4
  bit=0: literal. read 2 bytes a,b -> 4 pixels:
         nibble[j] = b bit(3-j) | b bit(7-j)<<1 |
                     a bit(3-j)<<2 | a bit(7-j)<<3
         output byte = 0x10 | nibble[j] (palette index 0..15)
"""
import argparse
import json
import struct
from pathlib import Path

from PIL import Image


def parse_header(header: bytes):
    if len(header) < 0x30:
        raise ValueError("short NPK016 header")
    if not (header.startswith(b"NPK016") or header.startswith(b"NPK16\x00")):
        raise ValueError(f"bad NPK016 magic: {header[:6]!r}")
    canvas_w, canvas_h = struct.unpack_from("<HH", header, 8)
    rect_w, rect_h = struct.unpack_from("<HH", header, 12)
    pal_u16 = struct.unpack_from("<16H", header, 16)
    palette = [(((v >> 8) & 15) * 17, ((v >> 4) & 15) * 17, (v & 15) * 17) for v in pal_u16]
    return canvas_w, canvas_h, rect_w, rect_h, palette


def decode_npk016(payload: bytes, width: int, height: int, stride: int = None):
    """Return RGB bytes for one NPK016 payload at rect width x height."""
    if width % 4:
        raise ValueError(f"width not divisible by 4: {width}")
    if stride is None:
        stride = width
    groups = width // 4
    out = bytearray()
    pos = 0
    ctrl = 0
    bits = 0
    for _ in range(height):
        gx = 0
        while gx < groups:
            if bits == 0:
                if pos >= len(payload):
                    raise ValueError("payload ended while reading control byte")
                ctrl = payload[pos]
                pos += 1
                bits = 8
            bit = ctrl & 1
            ctrl >>= 1
            bits -= 1
            if bit:
                if pos >= len(payload):
                    raise ValueError("payload ended in backreference")
                b = payload[pos]
                pos += 1
                ln = (b & 0x1F) + 1
                dist = ((b >> 3) & 0x0C) + 4
                if b & 0x80:
                    dist *= stride // 4
                if dist <= 0 or dist > len(out):
                    raise ValueError(f"bad backref dist={dist} outlen={len(out)}")
                for _ in range(ln * 4):
                    out.append(out[-dist])
                gx += ln
            else:
                if pos + 1 >= len(payload):
                    raise ValueError("payload ended in literal")
                a = payload[pos]
                b = payload[pos + 1]
                pos += 2
                for j in range(4):
                    v = (
                        ((b >> (3 - j)) & 1)
                        | (((b >> (7 - j)) & 1) << 1)
                        | (((a >> (3 - j)) & 1) << 2)
                        | (((a >> (7 - j)) & 1) << 3)
                    )
                    out.append(0x10 | v)
                gx += 1
        if gx != groups:
            raise ValueError(f"row overrun: groups={gx} expected={groups}")
    if pos != len(payload):
        raise ValueError(f"trailing payload: {len(payload) - pos}")
    if len(out) != width * height:
        raise ValueError(f"pixel count mismatch: {len(out)} != {width * height}")
    return bytes(out)


def decode_chunks(source: Path, table: Path, outdir: Path):
    raw = source.read_bytes()
    records = json.loads(table.read_text(encoding="utf-8"))["chunks"]
    outdir.mkdir(parents=True, exist_ok=True)
    results = []
    for rec in records:
        off, size = rec["offset"], rec["size"]
        chunk = raw[off:off + size]
        cw, ch, rw, rh, pal = parse_header(chunk[:0x30])
        pixels = decode_npk016(chunk[0x30:], rw, rh, rw)
        img = Image.new("RGB", (rw, rh))
        img.putdata([pal[b & 15] for b in pixels])
        png = outdir / rec["png"]
        img.save(png)
        results.append({"index": rec["index"], "offset": off, "size": size, "rect": [rw, rh], "png": str(png)})
    return results


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("table")
    ap.add_argument("outdir")
    a = ap.parse_args()
    for r in decode_chunks(Path(a.source), Path(a.table), Path(a.outdir)):
        print(r["index"], r["png"])
