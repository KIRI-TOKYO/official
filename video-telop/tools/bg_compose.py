# 画像と切り抜きマスクから、背景を入れかえた動画を作る（ふちに残る壁の色を取りのぞく）
# 使い方: compose.py 画像フォルダ マスクフォルダ 背景画像 出力.mp4
import sys, os, subprocess, numpy as np
from PIL import Image
ind, mkd, bgp, out = sys.argv[1:5]; W, H = 1080, 1920
bg = np.asarray(Image.open(bgp).convert('RGB').resize((W, H)), np.float32)
wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                       '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
for n in sorted(os.listdir(ind)):
    fr = np.asarray(Image.open(f'{ind}/{n}').convert('RGB'), np.float32)
    a = np.asarray(Image.open(f'{mkd}/{n}').convert('L').resize((W, H)), np.float32) / 255
    bgm = a < 0.02
    wall = np.full((H, 3), np.nan)
    for y in range(H):
        if bgm[y].sum() > 20: wall[y] = np.median(fr[y][bgm[y]], 0)
    ok = ~np.isnan(wall[:, 0]); ys = np.arange(H)
    for c in range(3): wall[:, c] = np.interp(ys, ys[ok], wall[ok, c])
    a3 = a[..., None]; wl = wall[:, None, :]
    fg = np.where(a3 > 0.98, fr, np.clip((fr - (1 - a3) * wl) / np.maximum(a3, 0.08), 0, 255))
    wr.stdin.write((fg * a3 + bg * (1 - a3)).clip(0, 255).astype(np.uint8).tobytes())
wr.stdin.close(); wr.wait()
