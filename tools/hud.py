import numpy as np
from PIL import Image, ImageDraw, ImageFont
G7 = 'fonts/galmuri/Galmuri7.ttf'
def mask(text, w, font=G7, size=8, x0=0, y0=0, spacing=0):
    f = ImageFont.truetype(font, size)
    im = Image.new('L', (w + 16, 16), 0); d = ImageDraw.Draw(im)
    x = x0
    for ch in text:
        d.text((x, y0), ch, font=f, fill=255)
        x += int(round(f.getlength(ch))) + spacing
    return (np.array(im)[:8, :w] >= 128), x - spacing
def hudstyle(m, top=3, bot=2, sh=1, split=4):
    """원본 HUD 글꼴 규칙: 윗부분 색3, 아랫부분 색2, 오른쪽/아래 그림자 색1"""
    h, w = m.shape; out = np.zeros((h, w), np.uint8)
    s = np.zeros_like(m); s[1:, 1:] |= m[:-1, :-1]; s[:, 1:] |= m[:, :-1]; s[1:, :] |= m[:-1, :]
    out[s & ~m] = sh
    for y in range(h):
        out[y][m[y]] = top if y < split else bot
    return out
