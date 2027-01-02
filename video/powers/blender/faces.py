"""Draws the face atlas (4x4 grid of 256px faces) used by the blocky rig.
Usage: python faces.py <out.png>
"""
import sys
from PIL import Image, ImageDraw

FACES = ['neutral', 'happy', 'grin', 'shocked', 'scared', 'angry', 'sad', 'smirk',
         'determined', 'crying', 'blink', 'worried', 'evil', 'talk', 'sleepy', 'cool']
S = 256


def eye(d, cx, cy, w=30, h=44, look=(0, 0), shine=True, lid=0.0):
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=w / 2, fill='#141418')
    if shine:
        d.ellipse([cx - 8 + look[0], cy - 16 + look[1], cx + 4 + look[0], cy - 4 + look[1]], fill='white')
    if lid > 0:
        d.rectangle([cx - w / 2 - 2, cy - h / 2 - 2, cx + w / 2 + 2, cy - h / 2 + h * lid], fill=(0, 0, 0, 0))


def brow(d, x0, y0, x1, y1, w=9):
    d.line([x0, y0, x1, y1], fill='#141418', width=w)


def face(name):
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    L, R, Y = 88, 168, 112
    ink = '#141418'
    if name == 'neutral':
        eye(d, L, Y); eye(d, R, Y); d.line([108, 178, 148, 178], fill=ink, width=10)
    elif name == 'happy':
        eye(d, L, Y); eye(d, R, Y); d.arc([86, 130, 170, 200], 20, 160, fill=ink, width=11)
    elif name == 'grin':
        d.arc([L - 20, Y - 14, L + 20, Y + 20], 200, 340, fill=ink, width=10); d.arc([R - 20, Y - 14, R + 20, Y + 20], 200, 340, fill=ink, width=10)
        d.chord([82, 140, 174, 212], 0, 180, fill=ink); d.chord([96, 142, 160, 168], 0, 180, fill='white')
    elif name == 'shocked':
        eye(d, L, Y - 4, 34, 52); eye(d, R, Y - 4, 34, 52); brow(d, 66, 62, 108, 56); brow(d, 148, 56, 190, 62)
        d.ellipse([110, 160, 146, 208], fill=ink)
    elif name == 'scared':
        eye(d, L, Y, 26, 46, (4, 0)); eye(d, R, Y, 26, 46, (4, 0)); brow(d, 66, 70, 106, 60); brow(d, 150, 60, 190, 70)
        d.line([98, 190, 110, 180, 122, 190, 134, 180, 146, 190, 158, 180], fill=ink, width=8)
    elif name == 'angry':
        eye(d, L, Y + 6, 30, 34); eye(d, R, Y + 6, 30, 34); brow(d, 62, 74, 112, 94, 12); brow(d, 144, 94, 194, 74, 12)
        d.arc([92, 176, 164, 220], 200, 340, fill=ink, width=11)
    elif name == 'sad':
        eye(d, L, Y + 4, 28, 38); eye(d, R, Y + 4, 28, 38); brow(d, 66, 80, 106, 70); brow(d, 150, 70, 190, 80)
        d.arc([96, 176, 160, 222], 200, 340, fill=ink, width=10)
    elif name == 'smirk':
        eye(d, L, Y, 30, 36); eye(d, R, Y, 30, 36); brow(d, 66, 78, 108, 74); brow(d, 148, 66, 190, 76)
        d.line([104, 182, 140, 182], fill=ink, width=10); d.arc([124, 150, 168, 186], 10, 90, fill=ink, width=10)
    elif name == 'determined':
        eye(d, L, Y + 4, 30, 36); eye(d, R, Y + 4, 30, 36); brow(d, 62, 80, 110, 90, 12); brow(d, 146, 90, 194, 80, 12)
        d.line([106, 184, 150, 180], fill=ink, width=11)
    elif name == 'crying':
        eye(d, L, Y, 30, 40); eye(d, R, Y, 30, 40); brow(d, 66, 76, 106, 66); brow(d, 150, 66, 190, 76)
        for x in (L, R):
            d.rounded_rectangle([x - 8, Y + 22, x + 8, Y + 110], radius=8, fill='#5fc8ff')
        d.arc([96, 176, 160, 222], 200, 340, fill=ink, width=10)
    elif name == 'blink':
        d.line([L - 18, Y, L + 18, Y], fill=ink, width=10); d.line([R - 18, Y, R + 18, Y], fill=ink, width=10)
        d.line([108, 178, 148, 178], fill=ink, width=10)
    elif name == 'worried':
        eye(d, L, Y, 28, 40, (-3, 0)); eye(d, R, Y, 28, 40, (-3, 0)); brow(d, 66, 76, 106, 66); brow(d, 150, 66, 190, 76)
        d.line([108, 184, 148, 178], fill=ink, width=9)
    elif name == 'evil':
        eye(d, L, Y + 6, 30, 30); eye(d, R, Y + 6, 30, 30); brow(d, 60, 76, 112, 96, 12); brow(d, 144, 96, 196, 76, 12)
        d.chord([84, 146, 172, 214], 0, 180, fill=ink)
        for x in range(98, 160, 14):
            d.polygon([(x, 180), (x + 7, 194), (x + 14, 180)], fill='white')
    elif name == 'talk':
        eye(d, L, Y); eye(d, R, Y); d.ellipse([106, 162, 150, 204], fill=ink); d.ellipse([116, 184, 140, 200], fill='#d9485f')
    elif name == 'sleepy':
        d.arc([L - 18, Y - 10, L + 18, Y + 14], 20, 160, fill=ink, width=9); d.arc([R - 18, Y - 10, R + 18, Y + 14], 20, 160, fill=ink, width=9)
        d.ellipse([118, 174, 138, 194], outline=ink, width=7)
    elif name == 'cool':
        d.rounded_rectangle([54, 92, 122, 134], radius=10, fill=ink); d.rounded_rectangle([134, 92, 202, 134], radius=10, fill=ink)
        d.line([122, 104, 134, 104], fill=ink, width=8); d.arc([96, 146, 168, 196], 20, 140, fill=ink, width=10)
    return im


def main(out):
    atlas = Image.new('RGBA', (S * 4, S * 4), (0, 0, 0, 0))
    for i, n in enumerate(FACES):
        big = face(n).resize((int(S * 1.5), int(S * 1.5)), Image.LANCZOS)
        o = (big.width - S) // 2
        atlas.paste(big.crop((o, o + 12, o + S, o + S + 12)), ((i % 4) * S, (i // 4) * S))
    atlas.save(out)


if __name__ == '__main__':
    main(sys.argv[1])
