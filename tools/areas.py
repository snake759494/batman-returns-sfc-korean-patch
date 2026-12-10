import sys, random; sys.path.insert(0, 'tools')
from pl import *
def area(a, rom=KR, n=24, chunk=15, tag='ka', seed=3):
    random.seed(seed)
    e = boot(rom); e.load(open('out/g0.bin', 'rb').read()); e.run(10)
    w = e.wram; w[0x76] = a; w[0x32] = 5; w[0x33] = 0; w[0x34] = 0; w[0x35] = 0
    sh = []
    for i in range(n):
        for k in range(chunk):
            w[0x8A] = 0x50; w[0x8C] = 5
            e.run(4, random.choice([('right', 'y'), ('right',), ('y',), ('right', 'b'), ('left', 'y')])); e.run(4)
        sh.append(e.image())
    open('out/%s%d.bin' % (tag, a), 'wb').write(e.save())
    sheet(sh, 'out/%s%d.png' % (tag, a), scale=0.5); e.close()
if __name__ == '__main__':
    for a in map(int, sys.argv[1:]): area(a)
