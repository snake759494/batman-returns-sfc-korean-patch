# -*- coding: utf-8 -*-
"""그래픽(압축 타일/타일맵) 한글화."""
import struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from lz import decomp, comp, ilv, deilv
from hud import mask, hudstyle

def f2(a): return ((a >> 16) & 0x7F) * 0x8000 + (a & 0x7FFF)

class Space:
    """확장 영역에 압축 스트림을 배치한다 (뱅크 경계 넘지 않음)."""
    def __init__(self, rom, bank):
        self.rom = rom; self.bank = bank; self.pc = 0x8000
    def put(self, data):
        if self.pc + len(data) > 0x10000: self.bank += 1; self.pc = 0x8000
        o = f2(self.bank << 16 | self.pc); self.rom[o:o + len(data)] = data
        addr = self.bank << 16 | self.pc; self.pc += len(data); return addr

_S = None
def repoint(rom, old, new):
    """뱅크 85 서술자 목록에서 old(24비트) 포인터를 new 로 바꾼다."""
    global _S
    if _S is None:
        from desc import streams; _S = streams()
    nb = struct.pack('<I', new)[:3]; n = 0
    for a, dest, ln in _S[old]:
        assert rom[a + 2:a + 5] == struct.pack('<I', old)[:3]
        rom[a + 2:a + 5] = nb; n += 1
    return n

def load(rom, ptr):
    o, h = decomp(rom, f2(ptr))
    return bytearray(ilv(o) if h & 0x8000 else o), h

def store(space, data, h):
    flag = h & 0x8000
    return space.put(comp(deilv(bytes(data)) if flag else bytes(data), flag))

# ---------------------------------------------------------------- 4bpp
def tile4(px):
    b = bytearray(32)
    for y in range(8):
        for x in range(8):
            v = int(px[y, x])
            for p in range(4):
                if v >> p & 1:
                    b[(p >> 1) * 16 + y * 2 + (p & 1)] |= 0x80 >> x
    return bytes(b)

def tile2(px):
    b = bytearray(16)
    for y in range(8):
        for x in range(8):
            v = int(px[y, x])
            if v & 1: b[y * 2] |= 0x80 >> x
            if v & 2: b[y * 2 + 1] |= 0x80 >> x
    return bytes(b)

def text_bitmap(text, font, size, w, h, x=None, y=0, thr=(), levels=(), center=None):
    f = ImageFont.truetype(font, size)
    im = Image.new('L', (w, h), 0); d = ImageDraw.Draw(im)
    if center is not None:
        tw = f.getlength(text); x = int(round(center - tw / 2))
    d.text((x, y), text, font=f, fill=255)
    a = np.array(im); out = np.zeros(a.shape, np.uint8)
    for t, lv in zip(thr, levels): out[a >= t] = lv
    return out

def tiles_from(bmp, tilemap_rows, start_tile, attr, uniq, gfxlist):
    """비트맵을 8x8로 잘라 중복 제거한 타일 번호 2차원 배열을 돌려준다."""
    H, W = bmp.shape; rows = []
    for ty in range(H // 8):
        row = []
        for tx in range(W // 8):
            px = bmp[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            if not px.any(): row.append(0); continue
            k = px.tobytes()
            if k not in uniq:
                uniq[k] = start_tile + len(gfxlist); gfxlist.append(px)
            row.append(uniq[k])
        rows.append(row)
    return rows
