import sys; sys.path.insert(0, 'tools')
from emu import Emu
from PIL import Image
KR = '../Batman Returns (USA) (한글).sfc'
def boot(rom=KR):
    e = Emu(rom if rom else None, sysdir='out') if rom else Emu(sysdir='out')
    return e
def sheet(imgs, path, cols=8, scale=0.5):
    w, h = imgs[0].size
    im = Image.new('RGB', (w * cols, h * ((len(imgs) + cols - 1) // cols)))
    for i, s in enumerate(imgs): im.paste(s, ((i % cols) * w, (i // cols) * h))
    im.resize((int(im.width * scale), int(im.height * scale))).save(path)
def start_game(e):
    e.run(300); e.press('start'); e.run(200); e.press('start')
