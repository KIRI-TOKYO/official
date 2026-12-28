# 仕上がり確認用のプレビュー動画、またはCapCutに乗せるだけの「テロップ動画」を作る
# 使い方: python3 preview.py caps.json 動画.mp4 出力.mp4 [--compare]
#   --compare: 左に元動画、右にぼかした動画＋テロップ（テロップ入りの完成動画と比べるとき）
# 焼き付け: python3 preview.py caps.json 動画.mp4 出力.mp4 --size 1080x1920 --only A,CY,CK --hq
# テロップ動画: python3 preview.py caps.json - 出力.mov --overlay [--size 1080x1920] [--green|--prores]
#   背景が透明な動画（QuickTime Animation、軽い）。--prores ならProRes 4444（重い）。--green なら緑の背景のMP4（CapCutのクロマキーで消す用）
import json, sys, os, subprocess
from PIL import Image, ImageDraw, ImageFont
caps = json.load(open(sys.argv[1])); video, out = sys.argv[2], sys.argv[3]
compare = '--compare' in sys.argv
# --only A,CY,CK ：この種類のテロップだけを描く（例：通常と胸元のテロップだけ動画に焼き付けて、キーワードはCapCutで入れる）
ONLY = set(sys.argv[sys.argv.index('--only') + 1].split(',')) if '--only' in sys.argv else None
HQ = '--hq' in sys.argv          # 焼き付けた完成用の動画を高画質で書き出す
overlay = '--overlay' in sys.argv
green = '--green' in sys.argv
size = sys.argv[sys.argv.index('--size') + 1] if '--size' in sys.argv else '720x1280'
W, H = (int(v) for v in size.split('x'))
K = W / 720                                  # 見た目は720×1280で決めてあるので、大きさに合わせて拡大する
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts')
BOLD, BLACK = f'{FONTS}/ZenMaruGothic-Bold.ttf', f'{FONTS}/ZenMaruGothic-Black.ttf'
THIN = f'{FONTS}/ZenMaruGothic-Regular.ttf'   # ふりがなは細字（太いとつぶれて読みにくい）
# 依頼者の希望で BIZ UDPゴシック に変更（「そ」「さ」「き」が教科書と同じ形。ゼンマルは「そ」がつながっている）。--zenmaru で元のフォント
if os.path.exists(f'{FONTS}/BIZUDPGothic-Bold.ttf') and '--zenmaru' not in sys.argv:
    BOLD = BLACK = f'{FONTS}/BIZUDPGothic-Bold.ttf'; THIN = f'{FONTS}/BIZUDPGothic-Regular.ttf'
KW = f'{FONTS}/Corporate-Logo-Bold-ver3.otf'  # キーワード（赤い大きな字）とそのふりがなは、コーポレート・ロゴ（依頼者の指定）
if not os.path.exists(KW): KW = BLACK
F = lambda p, s: ImageFont.truetype(p, s)
RED, YEL, ORG = (232, 32, 42), (255, 230, 0), (255, 138, 0)
STY = {  # 本文サイズ, ふりがなサイズ, 中心y, 箱, 文字色, フチ色, フチ幅, フォント
 'A':  (50, 22, 175, True,  (20,20,20), None, 0, BOLD),
 'R':  (50, 22, 175, True,  (20,20,20), None, 0, BOLD),   # ドラマのせりふ（見た目はAと同じ）
 'CK': (48, 21, 930, True,  (20,20,20), None, 0, BOLD),
 'CY': (48, 21, 930, True,  YEL, (20,20,20), 4, BLACK),
 'B':  (88, 30, 175, False, RED, (255,255,255), 9, KW),
 'D':  (72, 0, 175, False, ORG, (255,255,255), 8, BLACK),
}
def draw_cap(img, kind, lines):
    fs, rs, cy, box, col, sc, sw, fp = STY[kind]
    fs, rs, cy, sw = int(fs * K), int(rs * K), cy * K, round(sw * K)
    d = ImageDraw.Draw(img)
    while True:
        font, rfont, rbold = F(fp, fs), F(THIN, max(rs, 10)), F(fp, max(rs, 10))
        widths = [d.textlength(''.join(b for b,_,_ in l), font=font) for l in lines]
        if max(widths) <= W - 80 * K or fs < 20 * K: break
        fs = int(fs*0.92); rs = int(rs*0.92)
    has_r = [any(r for _,r,_ in l) for l in lines]
    rows_h = [fs + (rs+4 if hr else 0) for hr in has_r]
    gap = 10 * K; total = sum(rows_h) + gap*(len(lines)-1)
    y = cy - total/2
    if box:
        bw = max(widths)
        d.rounded_rectangle([(W-bw)/2-24*K, y-14*K, (W+bw)/2+24*K, y+total+24*K], radius=int(16*K), fill=(255,255,255,240))
    for l, w, hr, rh in zip(lines, widths, has_r, rows_h):
        x = (W - w)/2; ty = y + (rs+4*K if hr else 0)
        for b, r, c in l:
            bw = d.textlength(b, font=font)
            fc = RED if c == 'red' else YEL if c == 'yellow' else col
            fsc = (20,20,20) if c == 'yellow' else sc
            fsw = round(5 * K) if c == 'yellow' else sw
            d.text((x, ty), b, font=font, fill=fc, stroke_width=fsw, stroke_fill=fsc)
            if r:
                red = fc == RED   # 赤い文字のふりがなは太字のまま、それ以外は細字
                rf = rbold if red else rfont
                rw = d.textlength(r, font=rf)
                # ふりがなは親文字のすぐ上に置く（依頼者の希望：もう少し文字に近づける）。字の上端とふりがなの下端のすき間を2px（720幅で）にする
                ry = ty + font.getbbox('漢')[1] - rf.getbbox('あ')[3] - 2*K
                d.text((x+(bw-rw)/2, ry), r, font=rf, fill=fc if kind != 'CY' else (20,20,20),
                       stroke_width=(round(3*K) if red and fsw else round(2*K) if fsw else 0), stroke_fill=fsc if kind != 'CY' else None)
            x += bw
        y += rh + gap
tmp = os.path.dirname(out) + '/frames2'; os.makedirs(tmp, exist_ok=True)
allc = [(k, c) for k in caps for c in caps[k] if ONLY is None or k in ONLY]
cuts = sorted({0.0} | {round(c['s'],3) for _,c in allc} | {round(c['e'],3) for _,c in allc})
lst = []
# 最後のテロップが消えた後も、動画の終わりまで続ける（短いと動画の最後が切れる）
try: vdur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', video], capture_output=True, text=True).stdout)
except ValueError: vdur = 0
for i, t0 in enumerate(cuts):
    t1 = cuts[i+1] if i+1 < len(cuts) else max(t0 + 5, vdur + 1)
    img = Image.new('RGBA', (W, H), (0,177,64,255) if green else (0,0,0,0))
    for k, c in allc:
        if c['s'] <= t0 + 0.001 and c['e'] > t0 + 0.001: draw_cap(img, k, c['lines'])
    p = f'{i:04d}.png'; img.save(f'{tmp}/{p}'); lst.append((p, t1 - t0))
with open(f'{tmp}/list.txt', 'w') as f:
    for p, d in lst: f.write(f"file '{p}'\nduration {d:.3f}\n")
    f.write(f"file '{lst[-1][0]}'\n")
if overlay:   # テロップだけの動画（30fps）
    # 透明の動画は、軽い「QuickTime Animation」（変わらない所は記録しない）と、重いけど対応ソフトが多いProRes 4444の2種類
    enc = (['-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p'] if green else
           ['-c:v', 'prores_ks', '-profile:v', '4444', '-pix_fmt', 'yuva444p10le', '-alpha_bits', '16'] if '--prores' in sys.argv else
           ['-vf', 'fps=30,format=argb', '-c:v', 'qtrle'])
    vf = [] if '-vf' in enc else ['-vf', 'fps=30']
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{tmp}/list.txt',
                    *vf, *enc, out], check=True)
    sys.exit(0)
font = BLACK
fc = "[1:v]format=rgba[o];[0:v][o]overlay=0:0:shortest=1[v]" if not compare else (f"[0:v]split[a][b];[b]boxblur=18:2[bl];[1:v]format=rgba[o];[bl][o]overlay=0:0:shortest=1,"
      f"drawtext=fontfile={font}:text='Claude版':x=20:y=20:fontsize=36:fontcolor=white:box=1:boxcolor=black@0.6[r];"
      f"[a]drawtext=fontfile={font}:text='お手本':x=20:y=20:fontsize=36:fontcolor=white:box=1:boxcolor=black@0.6[l];"
      f"[l][r]hstack[v]")
subprocess.run(['ffmpeg','-v','error','-y','-i',video,'-f','concat','-safe','0','-i',f'{tmp}/list.txt',
  '-filter_complex',fc,'-map','[v]','-map','0:a','-c:v','libx264','-crf','18' if HQ else '28','-preset','medium' if HQ else 'veryfast',
  '-pix_fmt','yuv420p','-c:a','copy','-movflags','+faststart',out], check=True)
