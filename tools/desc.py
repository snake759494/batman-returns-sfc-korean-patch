import sys, struct; sys.path.insert(0, 'tools')
from lz import decomp
from pathlib import Path
R = (Path(__file__).resolve().parents[2] / 'Batman Returns (USA).sfc').read_bytes()
def f2(a): return ((a >> 16) & 0x7F) * 0x8000 + (a & 0x7FFF)
def streams():
    """뱅크 85 서술자 목록에서 (서술자 오프셋, 목적지, 포인터) 후보를 모은다."""
    out = {}
    for a in range(0x28000, 0x30000 - 6):
        p = R[a + 2] | R[a + 3] << 8 | R[a + 4] << 16
        if not (0x80 <= R[a + 4] <= 0x9F and p & 0x8000): continue
        dest = R[a] | R[a + 1] << 8
        try:
            o, h = decomp(R, f2(p))
        except Exception: continue
        if len(o) < 32 or (h & 0x7FFF) < 4: continue
        out.setdefault(p, []).append((a, dest, len(o)))
    return out
if __name__ == '__main__':
    s = streams(); print(len(s))
