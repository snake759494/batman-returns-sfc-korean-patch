import sys; sys.path.insert(0, 'tools')
from desc import *
from lz import gfx
from pl import *
def loaded(state, minlen=64):
    e = boot(None); e.load(open(state, 'rb').read()); e.run(1); v = bytes(e.vram); e.close()
    res = []
    for p, lst in streams().items():
        o, h = gfx(R, f2(p))
        for a, dest, n in lst:
            if dest >= 0x8000: continue
            vv = v[dest * 2: dest * 2 + n]
            if len(vv) == n and n >= minlen and any(o) and sum(x == y for x, y in zip(vv, o)) > 0.97 * n:
                res.append((hex(p), hex(a), hex(dest), n))
    return res
if __name__ == '__main__':
    for r in loaded(sys.argv[1]): print(r)
