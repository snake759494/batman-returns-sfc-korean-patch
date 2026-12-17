# -*- coding: utf-8 -*-
"""배트맨 리턴즈 (USA) 한글패치 빌더."""
import sys, struct, re
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).parent))
import ko

W = Path(__file__).resolve().parents[1]
ROOT = W.parent
SRC = ROOT / 'Batman Returns (USA).sfc'
OUT = ROOT / 'Batman Returns (USA) (한글).sfc'
FONT_MAIN = str(ROOT / 'SeoulHangangB.ttf')
FONT_BIG = str(ROOT / 'SeoulHangangEB.ttf')
FONT_SMALL = str(W / 'fonts/galmuri/Galmuri7.ttf')

def lorom(off): return 0x800000 | ((off // 0x8000) << 16) | 0x8000 | (off & 0x7FFF)
def file_of(addr): return ((addr >> 16) & 0x7F) * 0x8000 + (addr & 0x7FFF)

# ---------------------------------------------------------------- 문자 코드
CH = {' ': 0}
for i in range(10): CH[str(i)] = 2 + 2 * i
for i, c in enumerate("ABCDEFGHIJKLMNPQRSTUVWXYZ"): CH[c] = 0x16 + 2 * i
CH['O'] = 2
CH.update({'!': 0x48, ',': 0x4a, '.': 0x4c, "'": 0x4e, '-': 0x50, '?': 0x52, '“': 0x54, '”': 0x56, ':': 0x58})

GLYPHS = []          # 큰 본문용 한글 음절 목록
GIDX = {}
def gid(ch):
    if ch not in GIDX:
        GIDX[ch] = len(GLYPHS); GLYPHS.append(ch)
    return GIDX[ch]

TOK = re.compile(r'\{P([0-9A-F]{4})\}|\{FE([0-9A-F]{4})\}|\{FE\}|\{FD\}|\{([0-9A-F]{2})\}')
def encode(s):
    out = bytearray(); i = 0
    while i < len(s):
        m = TOK.match(s, i)
        if m:
            t = m.group(0)
            if m.group(1): out += struct.pack('<H', int(m.group(1), 16))
            elif m.group(2): out += b'\xfe' + struct.pack('<H', int(m.group(2), 16))
            elif t == '{FE}': out.append(0xfe)
            elif t == '{FD}': out.append(0xfd)
            else: out.append(int(m.group(3), 16))
            i = m.end(); continue
        c = s[i]; i += 1
        if '가' <= c <= '힣':
            g = gid(c); out += bytes([0x80 + (g >> 6), 0xA0 + (g & 63)])
        else:
            out.append(CH[c])
    return bytes(out)

def width(s):
    s = TOK.sub('', s)
    return sum(2 if '가' <= c <= '힣' else 1 for c in s)

# ---------------------------------------------------------------- 글꼴
def render(ch, font, size, thr, cell=16, levels=(2, 3), dy=0):
    f = ImageFont.truetype(font, size)
    im = Image.new('L', (64, 64), 0); dr = ImageDraw.Draw(im)
    dr.text((32, 32 + dy), ch, font=f, fill=255, anchor='mm')
    a = np.array(im)[32 - cell // 2:32 + cell // 2, 32 - cell // 2:32 + cell // 2]
    out = np.zeros(a.shape, np.uint8)
    for t, lv in zip(thr, levels): out[a >= t] = lv
    return out

def tile2bpp(px):  # 8x8 → 16 bytes
    b = bytearray()
    for y in range(8):
        lo = hi = 0
        for x in range(8):
            v = int(px[y, x]); lo |= (v & 1) << (7 - x); hi |= (v >> 1 & 1) << (7 - x)
        b += bytes([lo, hi])
    return bytes(b)

def glyph16(px):  # TL, BL, TR, BR
    return tile2bpp(px[:8, :8]) + tile2bpp(px[8:, :8]) + tile2bpp(px[:8, 8:]) + tile2bpp(px[8:, 8:])

# ---------------------------------------------------------------- 미니 어셈블러
class Asm:
    def __init__(self, org):
        self.org = org; self.b = bytearray(); self.lab = {}; self.fix = []
    @property
    def pc(self): return self.org + len(self.b)
    def L(self, n): self.lab[n] = self.pc
    def __call__(self, *bs):
        for x in bs:
            if isinstance(x, (bytes, bytearray)): self.b += x
            else: self.b.append(x & 0xFF)
        return self
    def w(self, v): self.b += struct.pack('<H', v & 0xFFFF); return self
    def l(self, v): self.b += struct.pack('<I', v)[:3]; return self
    def br(self, op, n):
        if op == 0x80: return self.brl(n)
        inv = {0x90: 0xB0, 0xB0: 0x90, 0xD0: 0xF0, 0xF0: 0xD0, 0x10: 0x30, 0x30: 0x10}[op]
        self.b += bytes([inv, 3]); return self.brl(n)
    def brs(self, op, n): self.b.append(op); self.fix.append(('r', len(self.b), n)); self.b.append(0); return self
    def brl(self, n): self.b.append(0x82); self.fix.append(('R', len(self.b), n)); self.b += b'\0\0'; return self
    def jsr(self, n): self.b.append(0x20); self.fix.append(('a', len(self.b), n)); self.b += b'\0\0'; return self
    def imm(self, n, op=0xA9):  # 레이블 주소 하위 16비트
        self.b.append(op); self.fix.append(('a', len(self.b), n)); self.b += b'\0\0'; return self
    def jsl(self, a): return self(0x22).l(a)
    def jml(self, a): return self(0x5C).l(a)
    def ldal(self, a): return self(0xAF).l(a)
    def stal(self, a): return self(0x8F).l(a)
    def done(self):
        for k, pos, n in self.fix:
            t = self.lab[n]
            if k == 'r':
                d = t - (self.org + pos + 1); assert -128 <= d < 128, (n, d); self.b[pos] = d & 0xFF
            elif k == 'R': self.b[pos:pos + 2] = struct.pack('<h', t - (self.org + pos + 2))
            else: self.b[pos:pos + 2] = struct.pack('<H', t & 0xFFFF)
        return bytes(self.b)

# RAM
KH, KY, KSLOT, TMP, TMP2, TMP3, TMPB, TMPC, TMPT, TMPN, TMPR = [0x7E7700 + 2 * i for i in range(11)]
TOPBUF, BOTBUF = 0x7E7740, 0x7E7780

def build():
    rom = bytearray(SRC.read_bytes())
    assert len(rom) == 0x100000
    rom += b'\xff' * 0x100000
    rom[0x7FD7] = 0x0B
    report = []

    # ============================================================ 텍스트
    def enc_entry(pos, a, b):
        s = pos + a + '{FD}' + b
        assert width(a) <= 26 and width(b) <= 26, (a, b)
        return encode(s) + b'\xff'
    units = {}          # 원본주소 → 새 바이트
    intro1 = [0xECDE, 0xED10, 0xED30, 0xED64, 0xED98, 0xEDC5, 0xEDE7, 0xEE17, 0xEE4A, 0xEE7E, 0xEE9B]
    intro2 = [0xEEA1, 0xEEB7, 0xEEE7, 0xEF12, 0xEF3E, 0xEF6A, 0xEF93, 0xEFBF, 0xEFE8, 0xF015, 0xF03D, 0xF049]
    for adr, (p, a, b) in zip(intro1, ko.INTRO1): units[adr] = enc_entry(p, a, b)
    for adr, (p, a, b) in zip(intro2, ko.INTRO2):
        assert width(a) <= 22 and width(b) <= 22, (a, b)
        units[adr] = enc_entry(p, a, b)
    def page(lines):
        s = '{P5204}' + lines[0] + '{FE5244}' + lines[1]
        if lines[2] is not None: s += '{FE5284}' + lines[2]
        for x in lines:
            if x: assert width(x) <= 26, x
        return encode(s) + b'\xff'
    for adr, pg in zip([0xF0A9, 0xF0F6, 0xF146, 0xF189], ko.BATMAN): units[adr] = page(pg)
    for adr, pg in zip([0xF1D9, 0xF229, 0xF276, 0xF2C1], ko.CATWOMAN): units[adr] = page(pg)
    units[0xF2F6] = encode(ko.BEGIN) + b'\xff'
    units[0xF04F] = rom[0x2F04F:0x2F04F + 0x5A]     # 공백 지우기 (원본 그대로)
    assert units[0xF04F][-1] == 0xff

    # 큰 글자 SCENE 문자열
    units[0xF3C4] = encode('{P5149}{E0}{E2}  {E4}{E6}{E8}{FE514E}{EE}') + b'\xff'
    units[0xF3D7] = rom[0x2F3D7:0x2F3F4]
    units[0xF3F4] = encode('{P514B}{E0}{E2} {EE}') + b'\xff'
    units[0xF3FE] = encode(ko.MISC['BONUS']) + b'\xff'
    units[0xF416] = encode(ko.MISC['READY']) + b'\xff'
    units[0xF422] = encode(ko.MISC['GO']) + b'\xff'
    units[0xF428] = encode(ko.MISC['READYCLR']) + b'\xff'
    stage_adr = [0xF434, 0xF44D, 0xF476, 0xF485, 0xF49A, 0xF4AE, 0xF4BD]
    for adr, name in zip(stage_adr, ko.STAGES):
        wd = width(name); col = 15 - wd // 2
        units[adr] = encode('{P%04X}' % (0x51E0 + col) + name) + b'\xff'
    units[0xF4D2] = encode(ko.MISC['CONTINUE']) + b'\xff'
    for adr, name in ko.BOSSES.items():
        assert width(name) <= 13
        units[adr] = encode('{P50C2}' + name) + b'\xff'
    for adr, s in ko.CUTS.items():
        units[adr] = encode(s) + b'\xff'
        # 대사 덩어리 검사: 따옴표 사이 각 단어 24칸 이하
        for q in re.findall('“([^“”]*)[“”]', s):
            assert all(width(w) <= 24 for w in q.split(' ')), q
            line = 0
            for w in q.split(' '):
                line = width(w) if line == 0 else (line + 1 + width(w) if line + 1 + width(w) <= 24 else width(w))
    units[0xFAB2] = rom[0x2FAB2:0x2FACD]
    units[0xFACD] = rom[0x2FACD:0x2FAF0]
    units[0xFAF0] = encode(ko.MISC['CATROAR']) + b'\xff'
    units[0xFB10] = encode(ko.ENDING) + b'\xff'
    cong = [0xFE2C, 0xFE5E, 0xFE8E, 0xFEBF]
    for adr, s in zip(cong, ko.CONGRATS): units[adr] = encode(s) + b'\xff'

    # 배치 영역 (파일 오프셋 [시작, 끝))
    regions = [[0x2ECDE, 0x2F31D], [0x2F3C4, 0x2F4E3], [0x2F501, 0x2FB9E], [0x2FE2C, 0x30000]]
    for a, b in regions: rom[a:b] = b'\xff' * (b - a)
    order = intro1 + intro2 + [0xF0A9, 0xF0F6, 0xF146, 0xF189, 0xF1D9, 0xF229, 0xF276, 0xF2C1, 0xF2F6, 0xF04F] + \
        [0xF3C4, 0xF3D7, 0xF3F4, 0xF3FE, 0xF416, 0xF422, 0xF428] + stage_adr + [0xF4D2] + list(ko.BOSSES) + \
        list(ko.CUTS) + [0xFAB2, 0xFACD, 0xFAF0, 0xFB10] + cong
    newaddr = {}
    ri = 0; cur = regions[0][0]
    for adr in order:
        data = units[adr]
        while cur + len(data) > regions[ri][1]:
            ri += 1; cur = regions[ri][0]
        rom[cur:cur + len(data)] = data
        newaddr[adr] = 0x8000 | (cur & 0x7FFF); cur += len(data)
    used = sum(len(units[a]) for a in order); cap = sum(b - a for a, b in regions)
    report.append('text bytes %d / %d' % (used, cap))
    # DARK KNIGHT (제자리)
    dk = encode(ko.MISC['DARKKNIGHT']) + b'\xff'; assert len(dk) <= 0x20
    rom[0x2FE0C:0x2FE0C + len(dk)] = dk

    # 포인터 갱신
    p = 0x2EC98
    for lst in (intro1, intro2, [0xF0A9, 0xF0F6, 0xF146, 0xF189], [0xF1D9, 0xF229, 0xF276, 0xF2C1]):
        for adr in lst:
            assert struct.unpack('<H', rom[p:p + 2])[0] == adr; rom[p:p + 2] = struct.pack('<H', newaddr[adr]); p += 2
        assert rom[p:p + 2] == b'\xff\xff'; p += 2
    for i, adr in enumerate(stage_adr):
        o = 0x8D32 + 2 * i; assert struct.unpack('<H', rom[o:o + 2])[0] == adr; rom[o:o + 2] = struct.pack('<H', newaddr[adr])
    for i in range(7):       # 보스 표 (85:F4F3 고정)
        o = 0x2F4F3 + 2 * i; old = struct.unpack('<H', rom[o:o + 2])[0]; rom[o:o + 2] = struct.pack('<H', newaddr[old])
    for i, adr in enumerate(cong):
        o = 0xA8F7 + 2 * i; assert struct.unpack('<H', rom[o:o + 2])[0] == adr; rom[o:o + 2] = struct.pack('<H', newaddr[adr])
    imms = {0x82AE38: 0xF2F6, 0x82B11B: 0xF04F, 0x9EFBA9: 0xF3D7, 0x80AC7C: 0xF3F4, 0x84F961: 0xF3FE, 0x9EFA0E: 0xF3FE,
            0x84E8B7: 0xF416, 0x84E881: 0xF422, 0x84E8BC: 0xF428, 0x87F88C: 0xF4D2, 0x86F436: 0xF55A, 0x86F46C: 0xF601,
            0x86F485: 0xF6DD, 0x86F4C8: 0xF753, 0x86F4E6: 0xF76B, 0x86F504: 0xF7A7, 0x86F54A: 0xF7B8, 0x86F609: 0xF820,
            0x86F63E: 0xF839, 0x86F65D: 0xF88C, 0x86F6D7: 0xF90A, 0x86F724: 0xFA16, 0x86F9CB: 0xFAB2, 0x9EFBB7: 0xFACD,
            0x82E480: 0xFAF0, 0x86F902: 0xFB10, 0x86F925: 0xFB10, 0x9EFA94: 0xF3C4}
    for at, adr in imms.items():
        o = file_of(at); assert rom[o] in (0xA0, 0xA9) and struct.unpack('<H', rom[o + 1:o + 3])[0] == adr, hex(at)
        rom[o + 1:o + 3] = struct.pack('<H', newaddr[adr])

    # ============================================================ 글꼴 데이터
    FONTBANK = 0xA1
    gdata = bytearray()
    for ch in GLYPHS: gdata += glyph16(render(ch, FONT_MAIN, 16, (90, 170)))
    assert len(gdata) <= 0x8000 * 4
    for i in range(0, len(gdata), 0x8000):
        o = file_of((FONTBANK + i // 0x8000) << 16 | 0x8000); rom[o:o + len(gdata[i:i + 0x8000])] = gdata[i:i + 0x8000]
    report.append('glyphs %d' % len(GLYPHS))

    # 큰 글자 (7 슬롯)
    bigtop = bytearray(); bigbot = bytearray()
    for k in range(7):
        if k < len(ko.BIG): px = render(ko.BIG[k], FONT_BIG, 16, (40, 110, 180), levels=(1, 2, 3))
        else: px = np.zeros((16, 16), np.uint8)
        bigtop += tile2bpp(px[:8, :8]) + tile2bpp(px[:8, 8:]); bigbot += tile2bpp(px[8:, :8]) + tile2bpp(px[8:, 8:])

    # 소형 글자 (갈무리7, 8x8 타일 1음절 1타일)
    sf = ImageFont.truetype(FONT_SMALL, 8)
    small = []; sidx = {}
    def stile(ch):
        if ch not in sidx:
            im = Image.new('L', (8, 8), 0); ImageDraw.Draw(im).text((0, 0), ch, font=sf, fill=255)
            a = np.array(im); px = np.where(a >= 128, 3, 0).astype(np.uint8)
            sidx[ch] = 0x80 + len(small); small.append(tile2bpp(px))
        return sidx[ch]
    def senc(s, n=None):
        b = bytes(0 if c == ' ' else stile(c) for c in s)
        if n is not None: assert len(b) <= n, s; b += b'\x00' * (n - len(b))
        return b
    # 옵션 블록 81:A925~
    o = 0xA923
    for pos, en, kr in ko.SMALL_OPT:
        assert struct.unpack('<H', rom[o:o + 2])[0] == pos, (hex(o), en)
        ln = len(en); o += 2
        rom[o:o + ln] = senc(kr, ln); o += ln
        assert rom[o] in (0xfe, 0xff); o += 1
    # 난이도 이름 (7칸+FF), 사운드 (위치+8칸+FF)
    o = rom.index(b'\x0f\x0b\x1d\x23\x00\x00\x00\xff', 0xA9A0)  # "EASY   "
    for kr in ko.SMALL_LEVEL:
        rom[o:o + 7] = senc(kr, 7); assert rom[o + 7] == 0xff; o += 8
    o = rom.index(b'\x1d\x1e\x0f\x1c\x0f\x19\x00\x00\xff', 0xA9C0)  # STEREO
    rom[o:o + 8] = senc(ko.SMALL_SOUND[0], 8); o += 11
    rom[o:o + 8] = senc(ko.SMALL_SOUND[1], 8)
    # 타이틀 메뉴
    o = rom.index(b'\x11\x0b\x17\x0f\x2a\x1d\x1e\x0b\x1c\x1e\xff', 0x8D40)
    rom[o:o + 10] = senc(ko.SMALL_TITLE['GAME START'], 10); TITLE_STR = o - 2
    o2 = rom.index(b'\x19\x1a\x1e\x13\x19\x18\x1d\xff', o)
    rom[o2:o2 + 7] = senc(ko.SMALL_TITLE['OPTIONS'], 7)

    # ============================================================ 그래픽 한글화
    from gfxpatch import Space, repoint, load, store, tile4, tile2, text_bitmap, tiles_from, f2 as gf2
    from hud import mask, hudstyle
    sp = Space(rom, 0xA4)
    # --- 타이틀 부제 (8타일 = 64px, 가운데)
    m, wd = mask(ko.TITLE_SUB, 64, font=FONT_SMALL, y0=-1)
    m, wd = mask(ko.TITLE_SUB, 64, font=FONT_SMALL, x0=(64 - wd) // 2, y0=-1)
    subtiles = []
    for k in range(8):
        px = np.where(m[:, k * 8:k * 8 + 8], 3, 0).astype(np.uint8)
        subtiles.append(0x80 + len(small)); small.append(tile2bpp(px))
    submap = b''.join(struct.pack('<H', 0x3D00 | t) for t in subtiles)

    # --- HUD 라벨: 영문 HUD 글자 타일(0x11A~0x121) 자리에 굽는다
    def setw(buf, r, c, v): buf[(r * 32 + c) * 2:(r * 32 + c) * 2 + 2] = struct.pack('<H', v)
    def getw(buf, r, c): return struct.unpack('<H', buf[(r * 32 + c) * 2:(r * 32 + c) * 2 + 2])[0]
    hf, hfh = load(rom, 0x938570); lbltile = {}; nt = 0x1A
    for en in ('TEST TUBE', 'BATMAN', 'SCORE'):
        for ch in ko.HUD_LABELS[en]:
            mm, _ = mask(ch, 8, font=FONT_SMALL, y0=-1)
            lbltile[ch] = 0x100 | nt; hf[nt * 16:nt * 16 + 16] = tile2bpp(hudstyle(mm, split=3)); nt += 1
    for t in range(nt, 0x2D): hf[t * 16:t * 16 + 16] = bytes(16)
    repoint(rom, 0x938570, store(sp, hf, hfh))
    # 구역 전환(박쥐 마크) 뒤에는 80:DE96 이 93:8000 의 비압축 사본(0x570바이트)을 다시 올린다. 같은 타일로 맞춘다.
    raw0 = gf2(0x938000); assert bytes(rom[raw0:raw0 + 0x570]) == bytes(load(rom, 0x938570)[0][:0x570])
    rom[raw0:raw0 + 0x570] = hf[:0x570]
    hm, hh = load(rom, 0x938D04)
    for r, c0, c1, kr in ((2, 3, 12, '시험관'), (3, 4, 10, '배트맨'), (2, 18, 23, '점수')):
        attr = getw(hm, r, c0) & 0xFC00
        for c in range(c0, c1): setw(hm, r, c, attr | 0x100)
        for i, ch in enumerate(kr): setw(hm, r, c1 - len(kr) + i, attr | lbltile[ch])
    repoint(rom, 0x938D04, store(sp, hm, hh))

    # --- HUD 이름표 (id×11타일)
    strips = bytearray()
    for i in range(25):
        mm, wd = mask(ko.HUD_NAMES.get(i, ''), 88, font=FONT_SMALL, y0=-1); assert wd <= 88, i
        st = hudstyle(mm, split=3)
        for k in range(11): strips += tile2bpp(st[:, k * 8:k * 8 + 8])

    # --- GAME OVER
    go, gh = load(rom, 0x8CDB0C)
    for k, ch in enumerate(ko.GAMEOVER):
        px = render(ch, FONT_BIG, 16, (40, 110, 180), levels=(1, 2, 3))
        for (t, sub) in ((2 + 2 * k, px[:8, :8]), (3 + 2 * k, px[:8, 8:]), (0x12 + 2 * k, px[8:, :8]), (0x13 + 2 * k, px[8:, 8:])):
            go[t * 16:t * 16 + 16] = tile2bpp(sub)
    repoint(rom, 0x8CDB0C, store(sp, go, gh))
    gm, gmh = load(rom, 0x9FE8B1)
    blank = getw(gm, 6, 5)
    for r in (6, 7):
        for c in range(7, 25): setw(gm, r, c, blank)
    for k, c in enumerate((11, 13, 17, 19)):
        setw(gm, 6, c, 0x3D02 + 2 * k); setw(gm, 6, c + 1, 0x3D03 + 2 * k)
        setw(gm, 7, c, 0x3D12 + 2 * k); setw(gm, 7, c + 1, 0x3D13 + 2 * k)
    repoint(rom, 0x9FE8B1, store(sp, gm, gmh))

    # --- 인트로 HOWEVER 페이지 (4bpp, 타일 0x200+)
    _, hgh = load(rom, 0x9F9F7A)
    uniq = {}; tl = [np.zeros((8, 8), np.uint8)]; uniq[tl[0].tobytes()] = 0
    left, lh = load(rom, 0x9FEB97); right, rh = load(rom, 0x9FEC9C)
    for r in range(32):
        for c in range(32): setw(left, r, c, 0x0600); setw(right, r, c, 0x0600)
    for li, line in enumerate(ko.HOWEVER):
        assert width(line) <= 30, line
        bmp = text_bitmap(line, FONT_MAIN, 16, 256, 16, x=16, thr=(90, 170), levels=(14, 15))
        rows = tiles_from(bmp, None, 0, 0, uniq, tl)
        for dy, row in enumerate(rows):
            for c, t in enumerate(row):
                if t: setw(left, 6 + 3 * li + dy, c, 0x0600 | t)
    assert len(tl) <= 0x100, len(tl)
    hg = b''.join(tile4(px) for px in tl)
    repoint(rom, 0x9F9F7A, store(sp, hg, hgh))
    repoint(rom, 0x9FEB97, store(sp, left, lh)); repoint(rom, 0x9FEC9C, store(sp, right, rh))
    report.append('however tiles %d' % len(tl))

    # --- THE BAT / THE CAT / THE PENGUIN
    _, tch = load(rom, 0x9CF80C)
    tm, tmh = load(rom, 0x9FEDAC)
    uniq = {}; tl = [np.zeros((8, 8), np.uint8)]; uniq[tl[0].tobytes()] = 0
    for r in range(32):
        for c in range(32): setw(tm, r, c, 0x0600)
    for word, row0 in zip(ko.TITLECARDS, (5, 13, 21)):
        bmp = text_bitmap(word, FONT_BIG, 24, 256, 24, y=0, thr=(50, 110, 170), levels=(13, 14, 15), center=215)
        rows = tiles_from(bmp, None, 0, 0, uniq, tl)
        for dy, row in enumerate(rows):
            for c, t in enumerate(row):
                if t: setw(tm, row0 + dy, c, 0x0600 | t)
    assert len(tl) <= 0x100, len(tl)
    repoint(rom, 0x9CF80C, store(sp, b''.join(tile4(px) for px in tl), tch))
    repoint(rom, 0x9FEDAC, store(sp, tm, tmh))
    report.append('titlecard tiles %d' % len(tl))

    # --- 스태프 롤 직함 (타일 0x160~0x17F, 코드 0x60~)
    ctl = []; cidx = {}
    def ctile(ch):
        if ch not in cidx:
            mm, _ = mask(ch, 8, font=FONT_SMALL, y0=-1)
            cidx[ch] = 0x60 + len(ctl); ctl.append(tile2bpp(np.where(mm, 3, 0).astype(np.uint8)))
        return cidx[ch]
    SM = {chr(65 + i): 0x0B + i for i in range(26)}; SM[' '] = 0; SM['&'] = 0x2E
    inv = {v: k for k, v in SM.items()}
    a_ = 0x2FB9E
    while a_ < 0x2FE0B:
        c = rom[a_]
        if c == 0xFE: a_ += 2; continue
        if c == 0xFF: a_ += 1; continue
        e_ = rom.index(b'\xff', a_ + 1)
        if c == 0xFD: a_ = e_ + 1; continue
        en = ''.join(inv.get(v, '?') for v in rom[a_ + 1:e_])
        if en in ko.CREDIT_HEAD:
            kr = ko.CREDIT_HEAD[en]; n = len(en); assert len(kr) <= n
            col = int(round(c + n / 2 - len(kr) / 2))
            b = bytes(0 if ch == ' ' else (0x2E if ch == '&' else ctile(ch)) for ch in kr)
            rom[a_] = col; rom[a_ + 1:e_] = b + b'\x00' * (n - len(b))
        a_ = e_ + 1
    assert len(ctl) <= 32, len(ctl)
    credtiles = b''.join(ctl)
    report.append('credit tiles %d' % len(ctl))

    assert len(small) <= 0x80, len(small)
    smalldata = b''.join(small)
    report.append('small tiles %d' % len(small))

    # ============================================================ 코드 (뱅크 A0)
    BANK = 0xA0
    a = Asm(BANK << 16 | 0x8000)
    # ---- 글리프 업로드: A=g → A=tile
    a.L('GLYPH')
    a(0x48)                                     # PHA
    a(0x29).w(0x01FF)(0x0A, 0x0A, 0x0A, 0x0A, 0x0A, 0x0A)(0x09).w(0x8000).stal(TMP2)
    a(0x68)(0x4A, 0x4A, 0x4A, 0x4A, 0x4A, 0x4A, 0x4A, 0x4A, 0x4A)(0x18, 0x69).w(FONTBANK).stal(TMP3)
    a(0xA5, 0x32)(0x29).w(0x00FF)
    a(0xC9).w(2).br(0xB0, 'g_n1')
    a(0xA9).w(0x280).stal(TMPB)(0xA9).w(96).stal(TMPC).br(0x80, 'g_sl')
    a.L('g_n1'); a(0xC9).w(9).br(0x90, 'g_oth')(0xC9).w(12).br(0xB0, 'g_oth')
    a(0xA9).w(0x130).stal(TMPB)(0xA9).w(20).stal(TMPC).br(0x80, 'g_sl')
    a.L('g_oth'); a(0xA9).w(0x080).stal(TMPB)(0xA9).w(32).stal(TMPC)
    a.L('g_sl')
    a.ldal(KSLOT)(0xCF).l(TMPC).br(0x90, 'g_ok')(0xA9).w(0)
    a.L('g_ok'); a(0xAA)(0x1A)(0xCF).l(TMPC).br(0x90, 'g_ok2')(0xA9).w(0)
    a.L('g_ok2'); a.stal(KSLOT)
    a(0x8A, 0x0A, 0x0A, 0x18)(0x6F).l(TMPB).stal(TMPT)
    a(0xA5, 0x00, 0x48)                          # LDA $00 / PHA
    a.ldal(TMP3)(0x85, 0x00)
    a.ldal(TMPT)(0x0A, 0x0A, 0x0A, 0x18, 0x69).w(0x5000)(0xA8)
    a.ldal(TMP2)(0xA2).w(0x0040).jsl(0x809240)
    a(0x68, 0x85, 0x00)
    a.ldal(TMPT)(0x60)
    # ---- g 계산: A=L, KH → A=g
    a.L('GCALC')
    a(0x38, 0xE9).w(0xA0).stal(TMP)
    a.ldal(KH)(0x38, 0xE9).w(0x80)(0x0A, 0x0A, 0x0A, 0x0A, 0x0A, 0x0A)(0x0F).l(TMP)(0x60)

    # ---- PUTC (9E:FC95 대체): Y=VRAM, $0A=코드
    a.L('PUTC')
    a(0x8B, 0x08, 0xC2, 0x30, 0x4B, 0xAB)
    a(0xA5, 0x0A, 0x29).w(0xFF)(0xC9).w(0x80).br(0x90, 'p_o1')(0xC9).w(0xA0).br(0xB0, 'p_chkl')
    a.stal(KH)(0x98).stal(KY)
    a.jsl(0x8091EC)(0xA9).w(0x3D00).jsl(0x809227).jsl(0x809227).jsl(0x809232).br(0x80, 'p_done')
    a.L('p_o1'); a.brl('p_orig')
    a.L('p_chkl'); a(0xC9).w(0xE0).br(0xB0, 'p_orig')(0xAA).ldal(KH).br(0xF0, 'p_orig')(0x8A).jsr('GCALC')
    a(0x5A).jsr('GLYPH')(0x7A).stal(TMPR)
    a(0x5A).ldal(KY)(0xA8).jsl(0x8091EC)
    a.ldal(TMPR)(0x09).w(0x3C00).jsl(0x809227)(0x1A).jsl(0x809227).jsl(0x809232)
    a(0x7A).jsl(0x8091EC)
    a.ldal(TMPR)(0x18, 0x69).w(0x3C02).jsl(0x809227)(0x1A).jsl(0x809227).jsl(0x809232)
    a(0xA9).w(0).stal(KH)
    a.L('p_done'); a(0xEE).w(0x1DB4)(0x28, 0xAB, 0x6B)
    a.L('p_orig'); a(0xA9).w(0).stal(KH)(0x28, 0xAB)
    a(0x8B, 0xE2, 0x20, 0xA9, 0x85, 0x48, 0xAB, 0xC2, 0x20).jml(0x9EFC9E)

    # ---- TILEW: A=코드, TMP=0(위)/1(아래) → A=타일 워드 (원본 FCB5 규칙). X 파괴
    a.L('TILEW')
    a(0x29).w(0xFF).br(0xF0, 't_sp')
    a(0xC9).w(0xC2).br(0x90, 't_tab')
    a(0xAA).ldal(TMP).br(0xF0, 't_raw')(0x8A)(0x18, 0x69).w(0x10).br(0x80, 't_or')
    a.L('t_raw'); a(0x8A).br(0x80, 't_or')
    a.L('t_tab'); a(0x18)(0x6F).l(TMP)(0xAA)(0xBF).l(0x85F36A)(0x29).w(0xFF).br(0xF0, 't_sp')
    a(0x89).w(0x80).br(0xD0, 't_or')(0x09).w(0x8080)
    a.L('t_or'); a(0x09).w(0x3D00)(0x60)
    a.L('t_sp'); a(0xA9).w(0x3D00)(0x60)

    # ---- 즉시 출력 (9E:FCE2 대체)
    a.L('LINE')
    a(0x08, 0xC2, 0x30)(0xA5, 0x0C).br(0xD0, 'l_orig')
    a(0xAC).w(0x1DB2)
    a.L('l_scan'); a(0xB9).w(0)(0x29).w(0xFF)(0xC9).w(0xFD).br(0xB0, 'l_orig')(0xC9).w(0x80).br(0x90, 'l_nx')(0xC9).w(0xE0).br(0x90, 'l_kor')
    a.L('l_nx'); a(0xC8).br(0x80, 'l_scan')
    a.L('l_orig'); a(0x28, 0x64, 0x0E, 0xAC).w(0x1DB2).jml(0x9EFCE7)
    a.L('l_kor')
    a(0xAC).w(0x1DB2)(0xA2).w(0)
    a.L('l_lp'); a(0xB9).w(0)(0x29).w(0xFF)(0xC9).w(0xFD).br(0xB0, 'l_p2')
    a(0xC9).w(0x80).br(0x90, 'l_nk')(0xC9).w(0xA0).br(0xB0, 'l_lc')
    a.stal(KH)(0x8A).stal(KY)(0xE8, 0xE8, 0xC8).br(0x80, 'l_lp')
    a.L('l_lc'); a(0xC9).w(0xE0).br(0xB0, 'l_nk')
    a(0xDA, 0x5A).jsr('GCALC').jsr('GLYPH')(0x7A, 0xFA)(0x09).w(0x3C00).stal(TMPR)
    a(0xDA).ldal(KY)(0xAA).ldal(TMPR)(0x9F).l(TOPBUF)(0x1A)(0x9F).l(BOTBUF)(0xFA)
    a.ldal(TMPR)(0x1A, 0x1A)(0x9F).l(TOPBUF)(0x1A)(0x9F).l(BOTBUF)
    a(0xE8, 0xE8, 0xC8).br(0x80, 'l_lp')
    a.L('l_nk')
    a(0x85, 0x0A)(0xDA, 0x5A)
    a(0xA9).w(0).stal(TMP)(0xA5, 0x0A).jsr('TILEW')(0x7A, 0xFA, 0xDA, 0x5A)(0x9F).l(TOPBUF)
    a(0xA9).w(1).stal(TMP)(0xA5, 0x0A).jsr('TILEW')(0x7A, 0xFA)(0x9F).l(BOTBUF)
    a(0xE8, 0xE8, 0xC8).br(0x80, 'l_lp')
    a.L('l_p2')
    a(0x84, 0x00)(0x8A).stal(TMPN)
    a(0xAC).w(0x1DB4).jsl(0x8091F1)(0xA2).w(0)
    a.L('l_r1'); a(0x8A)(0xCF).l(TMPN).br(0xB0, 'l_r1e')(0xBF).l(TOPBUF)(0xDA).jsl(0x809227)(0xFA, 0xE8, 0xE8).br(0x80, 'l_r1')
    a.L('l_r1e'); a.jsl(0x809232)
    a(0xAD).w(0x1DB4)(0x18, 0x69).w(0x20)(0xA8).jsl(0x8091F1)(0xA2).w(0)
    a.L('l_r2'); a(0x8A)(0xCF).l(TMPN).br(0xB0, 'l_r2e')(0xBF).l(BOTBUF)(0xDA).jsl(0x809227)(0xFA, 0xE8, 0xE8).br(0x80, 'l_r2')
    a.L('l_r2e'); a.jsl(0x809232)
    a(0xAD).w(0x1DB4)(0x18, 0x69).w(0x40)(0x8D).w(0x1DB4)
    a(0xA4, 0x00)(0xA9).w(0).stal(KH)(0x28, 0x6B)

    # ---- 큰 글자 (9E:FAAF 대체)
    a.L('BIG')
    a(0x5A, 0xDA, 0x8B)
    a(0xA9).w(0xDF).imm('BIGTOP', 0xA2)(0xA0).w(0xF420)(0x54, 0x7E, BANK)
    a(0xA9).w(0xDF).imm('BIGBOT', 0xA2)(0xA0).w(0xF520)(0x54, 0x7E, BANK)
    a(0xAB)
    a(0xA9).w(0x7E).jml(0x9EFAF3)

    # ---- 소형 글자 업로드 (80:990B 대체)
    a.L('SMALL')
    a(0x86, 0x00, 0x08, 0xE2, 0x20, 0x8B, 0x68, 0xC9, 0x81, 0xC2, 0x30).br(0xD0, 's_skip')
    a(0x8A)(0xC9).w(TITLE_STR).br(0xF0, 's_go')(0xC9).w(0xA923).br(0xD0, 's_skip')
    a.L('s_go')
    a(0xA5, 0x00, 0x48)(0xA9).w(BANK)(0x85, 0x00)(0xA0).w(0x5000 + 0x180 * 8)(0xA2).w(len(smalldata))
    a.imm('SMDATA').jsl(0x809240)
    a(0x68, 0x48)(0xC9).w(TITLE_STR).br(0xD0, 's_nosub')
    a.imm('SUBMAP')(0xA2).w(16)(0xA0).w(0x5000 + 20 * 32 + 12).jsl(0x809240)
    a.L('s_nosub'); a(0x68, 0x85, 0x00)
    a.L('s_skip'); a(0x28, 0xA5, 0x02).jml(0x80990F)

    # ---- HUD 이름표 (80:EC84 대체)
    a.L('NAME')
    a(0x08, 0xC2, 0x30)(0xAD).w(0x0000)(0x29).w(0x00FF).stal(TMP)
    a(0x0A, 0x0A, 0x0A, 0x0A).stal(TMP2)(0x0A, 0x18)(0x6F).l(TMP2).stal(TMP2)
    a.ldal(TMP)(0x0A, 0x0A, 0x0A, 0x0A, 0x0A, 0x0A, 0x0A, 0x18)(0x6F).l(TMP2)(0x18).imm('STRIPS', 0x69).stal(TMPT)
    a(0x0B, 0xA9).w(0)(0x5B)(0xA5, 0x00, 0x48)(0xA9).w(BANK)(0x85, 0x00)
    a.ldal(TMPT)(0xA2).w(176)(0xA0).w(0x5000 + 0x122 * 8).jsl(0x809240)
    a(0x68, 0x85, 0x00)(0x2B)
    a(0xE2, 0x20)
    for i in range(11):
        a(0xA9, 0x22 + i, 0x85, 0x24 + 2 * i)
    a(0x28, 0xE2, 0x20).jml(0x80ECC7)
    # ---- 스태프 롤 시작 (82:F7C3 대체)
    a.L('CRED')
    a(0x08, 0xC2, 0x30)(0xA9).w(0).stal(KSLOT)
    a(0x0B, 0xA9).w(0)(0x5B)(0xA5, 0x00, 0x48)(0xA9).w(BANK)(0x85, 0x00)
    a.imm('CREDT')(0xA2).w(len(credtiles))(0xA0).w(0x2000 + 0x160 * 8).jsl(0x809240)
    a(0x68, 0x85, 0x00)(0x2B)(0x28)
    a(0x9C).w(0x1C42)(0x9C).w(0x1C40).jml(0x82F7C9)

    a.L('STRIPS'); a(strips)
    a.L('SUBMAP'); a(submap)
    a.L('CREDT'); a(credtiles)
    a.L('BIGTOP'); a(bigtop)
    a.L('BIGBOT'); a(bigbot)
    a.L('SMDATA'); a(smalldata)
    code = a.done()
    co = file_of(BANK << 16 | 0x8000); rom[co:co + len(code)] = code
    report.append('code+data %d bytes' % len(code))

    def hook(at, target, expect):
        o = file_of(at); assert rom[o:o + len(expect)] == bytes(expect), (hex(at), rom[o:o + 6].hex())
        rom[o:o + 4] = bytes([0x5C]) + struct.pack('<I', target)[:3]
    hook(0x9EFC95, a.lab['PUTC'], [0x8B, 0xE2, 0x20, 0xA9])
    hook(0x9EFCE2, a.lab['LINE'], [0x64, 0x0E, 0xAC, 0xB2])
    hook(0x9EFAEE, a.lab['BIG'], [0x5A, 0xDA, 0xA9, 0x7E])
    hook(0x80990B, a.lab['SMALL'], [0x86, 0x00, 0xA5, 0x02])
    hook(0x80EC84, a.lab['NAME'], [0xC2, 0x20, 0xAD, 0x00])
    hook(0x82F7C3, a.lab['CRED'], [0x9C, 0x42, 0x1C, 0x9C])

    # 체크섬
    rom[0x7FDC:0x7FE0] = b'\xff\xff\x00\x00'
    s = sum(rom) & 0xFFFF
    rom[0x7FDC:0x7FE0] = struct.pack('<HH', s ^ 0xFFFF, s)
    OUT.write_bytes(rom)
    for r in report: print(r)
    return rom

if __name__ == '__main__':
    build()
