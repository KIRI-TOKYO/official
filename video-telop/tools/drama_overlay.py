# ドラマのせりふ（R）だけを、感情に合わせた色と動きで描いた「透明なテロップ動画」を作る
# 使い方: python3 drama_overlay.py caps.json 出力.mov [--size 1080x1920] [--preview 動画.mp4 出力.mp4]
# 台本で「R:怒り せりふ」のように感情を書いておく。感情：怒り・驚き・疑問・うれしい・あきれ・反省・決意（なしは ふつう）
import json, sys, os, math, random, subprocess
from PIL import Image, ImageDraw, ImageFont
caps = json.load(open(sys.argv[1])); out = sys.argv[2]
args = sys.argv[3:]
size = args[args.index('--size') + 1] if '--size' in args else '1080x1920'
W, H = (int(v) for v in size.split('x')); K = W / 720
FPS = 30
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts')
BLACK, BOLD = f'{FONTS}/ZenMaruGothic-Black.ttf', f'{FONTS}/ZenMaruGothic-Bold.ttf'
WHITE = (255, 255, 255)
#            文字の色            フチの色   動き
EMO = {'怒り':   ((228, 30, 36),   WHITE, 'shake'),
       '驚き':   ((30, 120, 230),  WHITE, 'pop'),
       '疑問':   ((110, 70, 200),  WHITE, 'tilt'),
       'うれしい': ((255, 95, 150), WHITE, 'float'),
       'あきれ': ((95, 95, 110),   WHITE, 'drop'),
       '反省':   ((90, 150, 220),  WHITE, 'sink'),
       '決意':   ((245, 130, 0),   WHITE, 'slide'),
       'ふつう': ((30, 30, 30),    WHITE, 'fade')}
FS, RS, CY = 62, 24, 175        # 文字の大きさ、ふりがなの大きさ、中心の高さ（720×1280のときの値）

def card(lines, emo):
    """せりふ1つ分の画像（透明な背景）を作る"""
    fill, stroke, _ = EMO.get(emo or 'ふつう', EMO['ふつう'])
    fs, rs = int(FS * K), int(RS * K)
    d0 = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    while True:
        font, rfont = ImageFont.truetype(BLACK, fs), ImageFont.truetype(BOLD, rs)
        widths = [d0.textlength(''.join(b for b, _, _ in l), font=font) for l in lines]
        if max(widths) <= W - 100 * K or fs < 30 * K: break
        fs = int(fs * 0.92); rs = int(rs * 0.92)
    sw, rsw = round(10 * K), round(4 * K)
    has_r = [any(r for _, r, _ in l) for l in lines]
    rows = [fs + (rs + 4 * K if hr else 0) for hr in has_r]
    gap = 8 * K
    cw, ch = int(max(widths) + 2 * sw + 20 * K), int(sum(rows) + gap * (len(lines) - 1) + 2 * sw + 20 * K)
    img = Image.new('RGBA', (cw, ch), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    y = sw + 10 * K
    for l, w, hr, rh in zip(lines, widths, has_r, rows):
        x = (cw - w) / 2; ty = y + (rs + 4 * K if hr else 0)
        for b, r, _ in l:
            bw = d.textlength(b, font=font)
            d.text((x, ty), b, font=font, fill=fill, stroke_width=sw, stroke_fill=stroke)
            if r:
                rw = d.textlength(r, font=rfont)
                d.text((x + (bw - rw) / 2, ty - rs - 4 * K), r, font=rfont, fill=fill, stroke_width=rsw, stroke_fill=stroke)
            x += bw
        y += rh + gap
    return img

ease = lambda u: 1 - (1 - max(0.0, min(1.0, u))) ** 3
def motion(kind, t, dur, rnd):
    """経過時間 t（秒）の、大きさ・角度・ずれ（ピクセル）・濃さ"""
    s, ang, dx, dy, a = 1.0, 0.0, 0.0, 0.0, min(1.0, t / 0.1)
    if kind == 'pop':                                   # ポンッと大きく出て、少し戻る
        s = 0.4 + 0.75 * ease(t / 0.12) if t < 0.12 else 1.15 - 0.15 * ease((t - 0.12) / 0.12)
    elif kind == 'shake':                               # ブルブル震える
        amp = (12 if t < 0.5 else 5) * K
        dx, dy, ang = (rnd.random() - .5) * amp, (rnd.random() - .5) * amp, (rnd.random() - .5) * 4
        s = 1.1 - 0.1 * ease(t / 0.15)
    elif kind == 'tilt':                                # 首をかしげるように傾く
        ang = 12 * math.exp(-3 * t) * math.sin(2 * math.pi * 2.2 * t) + 4
        s = 0.8 + 0.2 * ease(t / 0.15)
    elif kind == 'float':                               # ふわっと上がってきて、ゆらゆら
        dy = 30 * K * (1 - ease(t / 0.35)) + 4 * K * math.sin(2 * math.pi * 1.2 * t)
        a = min(1.0, t / 0.25)
    elif kind == 'drop':                                # 上からゆっくり落ちてくる
        dy = -18 * K * (1 - ease(t / 0.45)); a = min(1.0, t / 0.35)
    elif kind == 'sink':                                # しょんぼり下がっていく
        u = min(1.0, t / max(dur, 0.1)); dy = 22 * K * u; s = 1 - 0.08 * u; a = min(1.0, t / 0.2)
    elif kind == 'slide':                               # 左からシュッと入る
        dx = -90 * K * (1 - ease(t / 0.22)); a = min(1.0, t / 0.12)
        if 0.22 < t < 0.4: s = 1 + 0.06 * math.sin(math.pi * (t - 0.22) / 0.18)
    a *= min(1.0, max(0.0, (dur - t) / 0.1))           # 最後の0.1秒で消える
    return s, ang, dx, dy, a

tmp = os.path.splitext(out)[0] + '_frames'; os.makedirs(tmp, exist_ok=True)
blank = f'{tmp}/blank.png'; Image.new('RGBA', (W, H), (0, 0, 0, 0)).save(blank)
items = sorted(caps.get('R', []), key=lambda c: c['s'])
lst, t0, n = [], 0.0, 0
for c in items:
    s, e = round(c['s'] * FPS) / FPS, round(c['e'] * FPS) / FPS
    if s > t0: lst.append((blank, s - t0))
    img = card(c['lines'], c.get('emo')); kind = EMO.get(c.get('emo') or 'ふつう', EMO['ふつう'])[2]
    rnd = random.Random(int(s * 1000)); frames = max(1, round((e - s) * FPS))
    for f in range(frames):
        sc, ang, dx, dy, a = motion(kind, f / FPS, e - s, rnd)
        im = img.resize((max(1, int(img.width * sc)), max(1, int(img.height * sc))), Image.LANCZOS)
        if ang: im = im.rotate(ang, resample=Image.BICUBIC, expand=True)
        if a < 1: im.putalpha(im.getchannel('A').point(lambda v: int(v * a)))
        fr = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        fr.alpha_composite(im, (int(W / 2 - im.width / 2 + dx), int(CY * K - im.height / 2 + dy)))
        p = f'{tmp}/{n:05d}.png'; fr.save(p); n += 1; lst.append((p, 1 / FPS))
    t0 = s + frames / FPS
lst.append((blank, 1.0))
with open(f'{tmp}/list.txt', 'w') as fh:
    for p, d in lst: fh.write(f"file '{os.path.abspath(p)}'\nduration {d:.5f}\n")
    fh.write(f"file '{os.path.abspath(blank)}'\n")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{tmp}/list.txt',
                '-vf', f'fps={FPS},format=argb', '-c:v', 'qtrle', out], check=True)
if '--preview' in args:                                 # 確認用：動画に重ねたもの
    v, po = args[args.index('--preview') + 1], args[args.index('--preview') + 2]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', v, '-i', out, '-filter_complex',
                    f'[0:v]scale={W}:{H}[b];[b][1:v]overlay=0:0:eof_action=pass[v]', '-map', '[v]', '-map', '0:a',
                    '-c:v', 'libx264', '-crf', '24', '-preset', 'veryfast', '-c:a', 'copy', po], check=True)
print(f"ドラマのせりふ {len(items)}個 → {out}")
