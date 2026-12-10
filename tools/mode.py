import sys; sys.path.insert(0, 'tools')
from pl import *
def run(mode, stage, rom=KR, secs=20, step=60, tag=None, base='out/g0.bin', pre=None):
    e = boot(rom); e.load(open(base, 'rb').read()); e.run(10)
    if pre: pre(e)
    w = e.wram; w[0x72] = stage; w[0x32] = mode; w[0x33] = 0; w[0x34] = 0; w[0x35] = 0
    sh = []
    for i in range(secs * 60 // step):
        e.run(step); sh.append(e.image())
    sheet(sh, 'out/%s.png' % (tag or 'm%d_%d' % (mode, stage)))
    st = e.save(); e.close(); return st
