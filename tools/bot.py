import sys, random; sys.path.insert(0, 'tools')
from pl import *
def play(e, frames, tag, every=120, pat=None):
    random.seed(1); imgs = []; last = None; log = []
    for f in range(0, frames, 8):
        w = e.wram; w[0x8A] = 0x50; w[0x8C] = 5
        k = random.choice(pat or [('right', 'y'), ('right', 'y'), ('right',), ('y',), ('b',), ('right', 'b'), ('left', 'y'), ('up', 'y'), ('down', 'y')])
        e.run(4, k); e.run(4)
        st = (w[0x32], w[0x72])
        if st != last:
            log.append((e.frame, st)); last = st; imgs.append(e.image())
            open('out/%s_%d_%d.bin' % (tag, st[0], st[1]), 'wb').write(e.save())
        if f % every == 0: imgs.append(e.image())
    return imgs, log
if __name__ == '__main__':
    e = boot(); e.load(open(sys.argv[1], 'rb').read())
    imgs, log = play(e, int(sys.argv[2]), sys.argv[3], int(sys.argv[4]))
    print(log); sheet(imgs[-64:], 'out/%s.png' % sys.argv[3], scale=0.5)
    open('out/%s_end.bin' % sys.argv[3], 'wb').write(e.save()); e.close()
