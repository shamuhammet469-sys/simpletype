"""Final export: 12 fps Blender frames -> 1080x1920 24 fps MP4 with captions + voice/music/sfx mix.
Captions: 1-3 words at a time, heavy white text, black outline, one key word in orange, pop-in.

usage:  python export.py <frames_dir> <out.mp4>
        python export.py --still <frame.png> <time_s> <out.png>     (caption preview)
"""
import json, os, re, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, SRC_FPS = 1080, 1920, 24, 12
FONT = os.path.join(HERE, 'assets', 'Montserrat.ttf')
D = json.load(open(os.path.join(HERE, 'audio', 'words.json')))
DUR = D['duration'] + 0.6
if os.environ.get('LIMIT'): DUR = float(os.environ['LIMIT'])
SEGS = json.load(open(os.path.join(HERE, os.environ['CUT']))) if os.environ.get('CUT') else None
if SEGS: DUR = sum(b - a for _, a, b in SEGS)
def src_time(T):
    if not SEGS: return T
    off = 0.0
    for _, a, b in SEGS:
        if T < off + (b - a): return a + (T - off)
        off += b - a
    return SEGS[-1][2] - 1e-3
STOP = set('a an the in of to and or but is are was were it its it\'s i me my we us our you your he his she her they them their '
           'on at for with by from as has have had be been this that there then so if one up out off no not yet who what'.split())

def chunks():
    """group words: max 3 per chunk, break after punctuation or between lines."""
    out, cur = [], []
    words = D['words']
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        end_here = (len(cur) >= 3 or re.search(r'[.,?!]$', w['word']) or nxt is None or nxt['line'] != w['line']
                    or (len(cur) == 2 and len(''.join(x['word'] for x in cur)) > 13))
        if end_here:
            out.append(cur); cur = []
    res = []
    for i, c in enumerate(out):
        start = c[0]['start']
        nxt_start = out[i + 1][0]['start'] if i + 1 < len(out) else DUR
        end = min(nxt_start, c[-1]['end'] + 0.6)
        cand = [(len(re.sub(r'\W', '', x['word'])), j) for j, x in enumerate(c) if re.sub(r'\W', '', x['word']).lower() not in STOP]
        key = max(cand)[1] if cand and max(cand)[0] >= 4 else -1
        res.append(dict(words=[x['word'] for x in c], key=key, start=start, end=end))
    return res
CH = chunks()

def font(size):
    f = ImageFont.truetype(FONT, size)
    try: f.set_variation_by_name('Black')
    except Exception: pass
    return f
F = font(96)
WHITE, ORANGE, BLACK = (255, 255, 255), (255, 161, 38), (0, 0, 0)

_cache = {}
def caption_img(ci):
    if ci in _cache: return _cache[ci]
    c = CH[ci]
    words = c['words']
    space = F.getlength(' ')
    # wrap into lines no wider than 940 px
    lines, cur, wsum = [], [], 0
    for j, w in enumerate(words):
        wl = F.getlength(w)
        if cur and wsum + space + wl > 940: lines.append(cur); cur, wsum = [], 0
        cur.append((j, w)); wsum += (space if len(cur) > 1 else 0) + wl
    lines.append(cur)
    lh = 112; pad = 30
    img = Image.new('RGBA', (W, lh * len(lines) + pad * 2), (0, 0, 0, 0))
    shadow = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(img); ds = ImageDraw.Draw(shadow)
    for li, line in enumerate(lines):
        width = sum(F.getlength(w) for _, w in line) + space * (len(line) - 1)
        x = (W - width) / 2; y = pad + li * lh
        for j, w in line:
            col = ORANGE if j == c['key'] else WHITE
            ds.text((x, y + 8), w, font=F, fill=(0, 0, 0, 150), stroke_width=12, stroke_fill=(0, 0, 0, 150))
            d.text((x, y), w, font=F, fill=col, stroke_width=11, stroke_fill=BLACK)
            x += F.getlength(w) + space
    shadow = shadow.filter(ImageFilter.GaussianBlur(6))
    out = Image.alpha_composite(shadow, img)
    _cache[ci] = out
    return out

def draw_caption(frame, t):
    for ci, c in enumerate(CH):
        if c['start'] <= t < c['end']:
            img = caption_img(ci)
            a = t - c['start']
            s = 0.78 + 0.32 * min(1, a / .07) if a < .07 else (1.10 - 0.10 * min(1, (a - .07) / .07))
            if abs(s - 1) > .005:
                img = img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.BILINEAR)
            cy = int(H * 0.70)
            frame.alpha_composite(img, (int((W - img.width) / 2), int(cy - img.height / 2)))
            break
    return frame

def find_cuts(frames_dir, n):
    """source-frame indices where a new shot starts (big image change)."""
    import numpy as np
    cuts, prev = [0], None
    for i in range(n):
        p = os.path.join(frames_dir, f'f{i:05d}.png')
        if not os.path.exists(p): continue
        a = np.asarray(Image.open(p).convert('L').resize((48, 85)), dtype=np.float32)
        if prev is not None and np.abs(a - prev).mean() > 22: cuts.append(i)
        prev = a
    return cuts + [n]

def load_frame(frames_dir, t, last=[None, None]):
    idx = min(int(t * SRC_FPS + 1e-6), TOTAL_SRC - 1)
    p = os.path.join(frames_dir, f'f{idx:05d}.png')
    while not os.path.exists(p) and idx > 0:
        idx -= 1; p = os.path.join(frames_dir, f'f{idx:05d}.png')
    if last[0] != idx:
        last[0], last[1] = idx, Image.open(p).convert('RGB')
    src = last[1]
    # slow push-in over each shot (the renders hold still cameras)
    k = max(c for c in CUTS if c <= idx); k2 = min(c for c in CUTS if c > idx)
    f = (t * SRC_FPS - k) / max(1, k2 - k)
    z = 1.0 + 0.05 * max(0.0, min(1.0, f))
    cw, chh = src.width / z, src.height / z
    x0, y0 = (src.width - cw) / 2, (src.height - chh) * 0.42
    im = src.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + chh))
    im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=70, threshold=2))
    return im.convert('RGBA')

if __name__ == '__main__':
    if sys.argv[1] == '--still':
        im = Image.open(sys.argv[2]).convert('RGBA').resize((W, H), Image.LANCZOS)
        draw_caption(im, float(sys.argv[3])).convert('RGB').save(sys.argv[4]); sys.exit()
    frames_dir, out = sys.argv[1], sys.argv[2]
    TOTAL_SRC = int(D['duration'] * SRC_FPS) + 1
    CUTS = find_cuts(frames_dir, TOTAL_SRC); print('shots:', len(CUTS) - 1)
    A = os.path.join(HERE, 'audio')
    def cutf(inp, lab):
        if not SEGS: return f'[{inp}:a]anull[{lab}];'
        parts = ''.join(f'[{inp}:a]atrim={a0:.3f}:{b0:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={b0-a0-0.04:.3f}:d=0.04[{lab}{k}];'
                        for k, (_, a0, b0) in enumerate(SEGS))
        return parts + ''.join(f'[{lab}{k}]' for k in range(len(SEGS))) + f'concat=n={len(SEGS)}:v=0:a=1[{lab}];'
    CUTF = cutf(1, 'n') + (cutf(2, 'b') if not os.environ.get('BED') else '[2:a]anull[b];') + cutf(3, 'x')
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-i', f'{A}/narration.wav', '-i', f"{A}/{os.environ.get('BED', 'bed.wav')}", '-i', f'{A}/sfx.wav',
           '-filter_complex', CUTF +
           '[n]aresample=44100,asplit=2[v1][v2];[b]volume=0.42[bed];'
           '[bed][v1]sidechaincompress=threshold=0.02:ratio=6:attack=15:release=350[duck];'
           '[x]volume=0.55[fx];[v2][duck][fx]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]',
           '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p',
           '-c:a', 'aac', '-b:a', '192k', '-ar', '44100', '-t', f'{DUR:.2f}', '-shortest', '-movflags', '+faststart', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(DUR * FPS)
    for i in range(n):
        t = src_time(i / FPS)
        fr = draw_caption(load_frame(frames_dir, t), t)
        p.stdin.write(fr.convert('RGB').tobytes())
        if i % 240 == 0: print('export', i, '/', n, flush=True)
    p.stdin.close(); p.wait()
    print('wrote', out)
