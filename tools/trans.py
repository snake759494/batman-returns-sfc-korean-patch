"""구역 전환 효과($159A=0x11)를 원본과 같은 방식으로 일으켜 HUD 글꼴 복원을 확인한다."""
import sys, random; sys.path.insert(0, 'tools')
from pl import *
def trans(rom, tag, count=2, play=12):
    random.seed(1)
    e = boot(rom); start_game(e); e.run(1700); w = e.wram
    def hold(n, act=True):
        for i in range(n):
            w[0x8A] = 0x50; w[0x8C] = 3
            e.run(4, random.choice([('right', 'y'), ('right',), ('y',)]) if act else ()); e.run(4)
    hold(60); sh = [e.image()]
    for t in range(count):
        w[0x74] += 1; w[0x76] += 1; w[0x159A] = 0x11; w[0x159B] = 0; w[0x159C] = 0; w[0x159D] = 0
        for i in range(36): e.run(3); sh.append(e.image())
        e.run(200); sh.append(e.image())
        for i in range(play): hold(20); sh.append(e.image())
        print(tag, 'area', w[0x76], 'state', w[0x159A] | w[0x159B] << 8)
    open('out/%s.bin' % tag, 'wb').write(e.save())
    sheet(sh, 'out/%s.png' % tag, cols=10, scale=0.6); e.close(); return sh
if __name__ == '__main__':
    trans(None, 'to'); trans(KR, 'tk')
