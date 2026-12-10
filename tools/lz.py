import struct
def decomp(r, off):
    hdr = struct.unpack('<H', r[off:off + 2])[0]; n = hdr & 0x7FFF
    out = bytearray(); ring = bytearray(0x400); y = 2
    def put(v): ring[len(out) & 0x3FF] = v; out.append(v)
    while y < n:
        op = r[off + y]; y += 1
        if op < 0x80:
            cnt = (op >> 2) + 2; lo = r[off + y]; y += 1
            src = (((op << 8) | lo) - 0x3DF) & 0x3FF
            for i in range(cnt): put(ring[src]); src = (src + 1) & 0x3FF
        elif op < 0xA0:
            for i in range(op & 0x1F): put(r[off + y]); y += 1
        elif op < 0xC0:
            for i in range((op & 0x1F) + 1): put(0); put(r[off + y]); y += 1
        elif op < 0xE0:
            v = r[off + y]; y += 1
            for i in range((op & 0x1F) + 2): put(v)
        elif op < 0xFF:
            for i in range((op & 0x1F) + 2): put(0)
        else:
            k = r[off + y]; y += 1
            for i in range(k + 2): put(0)
    return bytes(out), hdr
def comp(data, flag=0):
    """리터럴/0채움/값채움만 쓰는 단순 압축."""
    o = bytearray(); i = 0; lit = bytearray()
    def flush():
        while lit:
            k = min(31, len(lit)); o.append(0x80 | k); o.extend(lit[:k]); del lit[:k]
    while i < len(data):
        j = i
        while j < len(data) and data[j] == data[i] and j - i < 32: j += 1
        run = j - i
        if run >= 3:
            flush()
            if data[i] == 0: o.append(0xE0 | (run - 2))
            else: o += bytes([0xC0 | (run - 2), data[i]])
            i = j
        else:
            lit.append(data[i]); i += 1
    flush()
    return struct.pack('<H', (len(o) + 2) | flag) + bytes(o)

def ilv(o):
    o = bytearray(o); out = bytearray(o)
    for b in range(0, len(o) - len(o) % 16, 16):
        for i in range(8): out[b + 2 * i] = o[b + i]; out[b + 2 * i + 1] = o[b + 8 + i]
    return bytes(out)
def deilv(o):
    out = bytearray(o)
    for b in range(0, len(o) - len(o) % 16, 16):
        for i in range(8): out[b + i] = o[b + 2 * i]; out[b + 8 + i] = o[b + 2 * i + 1]
    return bytes(out)
def gfx(r, off):
    o, h = decomp(r, off)
    return (ilv(o) if h & 0x8000 else o), h
