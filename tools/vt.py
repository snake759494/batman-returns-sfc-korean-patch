import numpy as np
from PIL import Image
def tiles2bpp(v, base_word, n, cols=16, scale=3):
    rows = (n + cols - 1) // cols; im = np.zeros((rows * 9, cols * 9), np.uint8)
    for t in range(n):
        o = (base_word + t * 8) * 2
        for y in range(8):
            lo, hi = v[o + 2 * y], v[o + 2 * y + 1]
            for x in range(8):
                im[(t // cols) * 9 + y, (t % cols) * 9 + x] = ((lo >> (7 - x)) & 1 | ((hi >> (7 - x)) & 1) << 1) * 80 + 15
    return Image.fromarray(im).resize((cols * 9 * scale, rows * 9 * scale), Image.NEAREST)
def tiles4bpp(v, base_word, n, cols=16, scale=2):
    rows = (n + cols - 1) // cols; im = np.zeros((rows * 9, cols * 9), np.uint8)
    for t in range(n):
        o = (base_word + t * 16) * 2
        for y in range(8):
            b = [v[o + 2 * y], v[o + 2 * y + 1], v[o + 16 + 2 * y], v[o + 17 + 2 * y]]
            for x in range(8):
                c = sum(((b[i] >> (7 - x)) & 1) << i for i in range(4))
                im[(t // cols) * 9 + y, (t % cols) * 9 + x] = c * 16
    return Image.fromarray(im).resize((cols * 9 * scale, rows * 9 * scale), Image.NEAREST)
