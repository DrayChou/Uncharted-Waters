#!/usr/bin/env python3
"""Render IAE1-6 / IAP1-2 sprite containers (LS11-decoded members) to PNG.

Member layout (verified against IAE1/000.bin):
  - metadata table at offset 0, entries of 8 bytes each:
        b0, b1 = unused/padding
        b2     = columns  (sprite width  = columns * 8 pixels)
        b3     = rows     (sprite height = rows pixels)
        b4,b5  = unused
        b6,b7  = BE u16   = byte offset of sprite bitmap within the member
  - entry count is inferred: read entries until start offsets stop increasing
    or a sentinel (cols==0 and rows==255) is hit.
  - each sprite bitmap = 4-plane interleaved 8-pixel blocks (3 bpp + pad):
        bytes per row = (width/8) * 4
        pixel j of an 8-px group: colorIndex = bit_j(plane0) | bit_j(plane1)<<1
                                 | bit_j(plane2)<<2 | bit_j(plane3)<<3   (MSB first)
Palette: PAL.DAT (256 RGB triplets) if present, else greyscale index map.
"""
import os, struct, sys
from PIL import Image

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ls11")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rendered")
os.makedirs(OUT, exist_ok=True)

def load_palette():
    pal_path = os.path.join(os.path.dirname(BASE), "..", "PAL.DAT")
    pal_path = os.path.normpath(pal_path)
    if os.path.exists(pal_path):
        d = open(pal_path, "rb").read()
        if len(d) >= 768:
            pal = [(d[i*3], d[i*3+1], d[i*3+2]) for i in range(256)]
            return pal
    # fallback: 16 greyscale-ish
    return [(i*16, i*16, i*16) for i in range(256)]

def decode_planar(src, w, h):
    px = bytearray(w*h)
    ngrp = w // 8
    for y in range(h):
        row = src[y*ngrp*4:(y+1)*ngrp*4]
        if len(row) < ngrp*4:
            return None
        for g in range(ngrp):
            p0, p1, p2, p3 = row[g*4:g*4+4]
            base = y*w + g*8
            for j in range(8):
                b = 7 - j
                px[base+j] = ((p0>>b)&1) | (((p1>>b)&1)<<1) | (((p2>>b)&1)<<2) | (((p3>>b)&1)<<3)
    return px

def parse_sprites(raw):
    sprites = []
    i = 0
    last_start = -1
    while i*8 + 8 <= len(raw):
        e = raw[i*8:(i+1)*8]
        cols, rows = e[2], e[3]
        start = struct.unpack('>H', e[6:8])[0]
        if cols == 0 and rows == 255:
            break
        if start <= last_start or start == 0:
            break
        if start >= len(raw):
            break
        sprites.append((cols, rows, start))
        last_start = start
        i += 1
        if i > 512:
            break
    return sprites

def render_member(name, member, pal):
    raw = open(os.path.join(BASE, name, member), "rb").read()
    sprites = parse_sprites(raw)
    if not sprites:
        return None
    # compute total canvas: lay sprites left to right, each its own height
    decoded = []
    for cols, rows, start in sprites:
        w, h = cols*8, rows
        need = (w//8)*4*h
        bmp = raw[start:start+need]
        if len(bmp) < need:
            continue
        px = decode_planar(bmp, w, h)
        if px is None:
            continue
        decoded.append((w, h, px))
    if not decoded:
        return None
    total_w = sum(w for w, _, _ in decoded)
    max_h = max(h for _, h, _ in decoded)
    img = Image.new("P", (total_w, max_h))
    img.putpalette([c for triple in pal for c in triple])
    xoff = 0
    for w, h, px in decoded:
        # build indexed image from planar pixels
        sub = Image.frombytes("P", (w, h), bytes(px))
        img.paste(sub, (xoff, 0))
        xoff += w
    return img

def main():
    pal = load_palette()
    containers = ["IAE1","IAE2","IAE3","IAE4","IAE5","IAE6","IAP1","IAP2"]
    total = 0
    for cname in containers:
        cdir = os.path.join(BASE, cname)
        if not os.path.isdir(cdir):
            continue
        members = sorted(os.listdir(cdir))
        for member in members:
            img = render_member(cname, member, pal)
            if img is None:
                continue
            outp = os.path.join(OUT, f"{cname}_{member.replace('.bin','')}.png")
            img.save(outp)
            total += 1
        print(f"{cname}: done")
    print(f"rendered {total} sprite sheets -> {OUT}")

if __name__ == "__main__":
    main()