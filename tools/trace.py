import sys; sys.path.insert(0, 'tools')
from cpu65 import CPU
ROM = open('../Batman Returns (USA).sfc', 'rb').read()
def trace_reads(state, lo, hi, n=3000000, nmi_every=40000, rom=ROM):
    c = CPU(rom); c.load_state(state); hits = {}
    cur = [0]
    c.trace = lambda cc, pc: cur.__setitem__(0, pc)
    def rh(a, v):
        if lo <= a < hi: hits[cur[0]] = hits.get(cur[0], 0) + 1
    c.read_hook = rh
    for i in range(n // nmi_every):
        try: c.run(nmi_every)
        except Exception as ex: print('ERR', ex, hex(cur[0])); break
        c.nmi()
    return hits
