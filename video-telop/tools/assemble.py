# 撮影クリップを順番につなげて、無音を詰めた動画を作る（画質はそのまま）
# 使い方: python3 assemble.py 出力.mp4 クリップ1 クリップ2 ... [--pause 0.6] [--edge 0.15]
#   --edge : クリップの最初と最後に残す無音（秒）。クリップのつなぎ目の間は、前後合わせて約0.3秒になる
#   --pause: 話の途中の間がこれより長ければ、この長さまで詰める（秒）
# 縦向きのスマホ動画（回転の情報つき）も、正しい向き（1080×1920）で書き出す。
import sys, subprocess, json
import numpy as np
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = float(args[i+1]); del args[i:i+2]; return v
    return default
PAUSE, EDGE = opt('--pause', 0.6), opt('--edge', 0.15)
out, clips = args[0], args[1:]
SR = 16000

def voiced_runs(path):
    pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'],
                         capture_output=True, check=True).stdout
    au = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
    n = len(au) // 160
    db = 20 * np.log10(np.sqrt((au[:n*160].reshape(n, 160) ** 2).mean(1)) + 1e-9)
    on = db > db.max() - 38
    runs, j = [], 0
    while j < n:
        if on[j]:
            k = j
            while k < n and (on[k] or on[k:k+15].any()): k += 1   # 0.15秒より短い途切れは続きとみなす
            if k - j >= 8: runs.append((j / 100, k / 100))
            j = k
        else: j += 1
    return runs, len(au) / SR

keep = []   # (クリップ番号, 開始, 終わり)
for ci, c in enumerate(clips):
    runs, dur = voiced_runs(c)
    if not runs: continue
    segs = [[max(0, runs[0][0] - EDGE), runs[0][1]]]
    for a, b in runs[1:]:
        gap = a - segs[-1][1]
        if gap > PAUSE: segs[-1][1] += PAUSE / 2; segs.append([a - PAUSE / 2, b])   # 長い間は PAUSE 秒に詰める
        else: segs[-1][1] = b
    segs[-1][1] = min(dur, segs[-1][1] + EDGE)
    for a, b in segs: keep.append((ci, a, b))
    print(f"{c}: {dur:.1f}秒 → {sum(b - a for a, b in segs):.1f}秒（{len(segs)}区間）")

# 区間を1つずつ書き出してからつなげる（全部を1回で処理するとメモリが足りなくなった）
import os, tempfile
tmp = tempfile.mkdtemp(dir=os.path.dirname(os.path.abspath(out)))
lst = []
for i, (ci, a, b) in enumerate(keep):
    seg = f"{tmp}/{i:03d}.mkv"
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{a:.3f}', '-i', clips[ci], '-t', f'{b - a:.3f}',
                    '-vf', 'scale=1080:1920,setsar=1,fps=30', '-c:v', 'libx264', '-crf', '16', '-preset', 'medium',
                    '-pix_fmt', 'yuv420p', '-c:a', 'pcm_s16le', '-ar', '48000', '-ac', '2', seg], check=True)
    lst.append(seg)
with open(f"{tmp}/list.txt", 'w') as fh:
    for s in lst: fh.write(f"file '{s}'\n")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f"{tmp}/list.txt",
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], check=True)
for s in lst: os.remove(s)
os.remove(f"{tmp}/list.txt"); os.rmdir(tmp)
tot = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out],
                           capture_output=True, text=True).stdout)
print(f"つなげた長さ: {tot:.1f}秒")
json.dump([{'clip': clips[ci], 'start': a, 'end': b} for ci, a, b in keep], open(out + '.cuts.json', 'w'), ensure_ascii=False, indent=1)
