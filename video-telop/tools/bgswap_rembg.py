# 人と持ち物を切り抜いて背景を入れかえる（rembg の isnet-general-use。手に持ったタブレットも残る）
# 使い方: U2NET_HOME=models python3 -I tools/bgswap_rembg.py 入力.mp4 出力.mp4 開始 長さ 区間:背景 ...（区間は動画全体の秒。背景は画像 か #RRGGBB。モデルは初回に models/ へ自動で入る。1コマ約1.2秒）
import sys, subprocess, numpy as np
from PIL import Image
from rembg import remove, new_session
# --wallfix : 「壁の色ではない所」もマスクに足す（動いてぼけた手やガラスのコップが透けるのを防ぐ。白い壁の撮影向け）
#             このとき、コマどうしを混ぜない（混ぜると速く動く手が透けた）
WALLFIX = '--wallfix' in sys.argv
if WALLFIX: sys.argv.remove('--wallfix'); sys.path.insert(0, __import__('os').path.dirname(__file__)); from wallfix import wall_fill
inp, out, ss, dur = sys.argv[1:5]; W, H = 1080, 1920; segs = []
for a in sys.argv[5:]:
    r, bg = a.split(':', 1); s, e = map(float, r.split('-'))
    if bg.startswith('#'): arr = np.full((H, W, 3), [int(bg[i:i+2], 16) for i in (1, 3, 5)], np.float32)
    else: arr = np.asarray(Image.open(bg).convert('RGB').resize((W, H)), np.float32)
    segs.append((s, e, arr))
sess = new_session('isnet-general-use')
rd = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', ss, '-t', dur, '-i', inp, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                       '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
i = 0; t0 = float(ss); prev = None
while True:
    buf = rd.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3); t = t0 + i / 30
    bg = next((b for s, e, b in segs if s <= t < e), None)
    if bg is None: o = fr
    else:
        m = np.asarray(remove(Image.fromarray(fr), session=sess, only_mask=True), np.float32) / 255
        if WALLFIX: m = wall_fill(fr.astype(np.float32), m)
        elif prev is not None: m = 0.75 * m + 0.25 * prev      # ちらつきを少しおさえる
        prev = m; a3 = m[..., None]
        o = (fr * a3 + bg * (1 - a3)).astype(np.uint8)
    wr.stdin.write(o.tobytes()); i += 1
    if i % 60 == 0: print(i, 'frames', flush=True)
wr.stdin.close(); wr.wait()
