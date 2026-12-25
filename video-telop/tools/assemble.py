# 撮影クリップを順番につなげて、無音を詰めた動画を作る（画質はそのまま）
# 使い方: python3 assemble.py 出力.mp4 クリップ1 クリップ2 ... [--pause 0.6] [--edge 0.15]
#   --edge : クリップの最初と最後に残す無音（秒）。クリップのつなぎ目の間は、前後合わせて約0.3秒になる
#   --pause: 話の途中の間がこれより長ければ、この長さまで詰める（秒）
#   --swipe 4 : 4本目のクリップのあとに左スワイプ（0.5秒）を入れる。カンマで複数（例：4,9）
#   --cut 6:15.22-17.20 : 6本目のクリップの15.22〜17.20秒を切る（言い直しや、いらない言葉を消す）。カンマで複数
#   --keep 2:0-4.3 : 2本目のクリップの0〜4.3秒は、声がなくても残す（お茶を飲むなどの演技）。カンマで複数
# 縦向きのスマホ動画（回転の情報つき）も、正しい向き（1080×1920）で書き出す。
# 口と音がずれないように、区間の切れ目は1コマ（1/30秒）単位にそろえ、映像と音の長さをぴったり同じにする。
import sys, subprocess, json
import numpy as np
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = float(args[i+1]); del args[i:i+2]; return v
    return default
PAUSE, EDGE = opt('--pause', 0.6), opt('--edge', 0.15)
CUTS = []
if '--cut' in args:
    i = args.index('--cut')
    for r in args[i+1].split(','):
        n, rng = r.split(':'); a0, b0 = map(float, rng.split('-')); CUTS.append((int(n) - 1, a0, b0))
    del args[i:i+2]
KEEPS = []
if '--keep' in args:
    i = args.index('--keep')
    for r in args[i+1].split(','):
        n, rng = r.split(':'); a0, b0 = map(float, rng.split('-')); KEEPS.append((int(n) - 1, a0, b0))
    del args[i:i+2]
SWIPE = []
if '--swipe' in args:
    i = args.index('--swipe'); SWIPE = [int(v) for v in args[i+1].split(',')]; del args[i:i+2]
FPS, SW = 30, 0.5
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
    for c0, a0, b0 in KEEPS:                    # 声がなくても残す区間（演技など）を足して、重なる区間をまとめる
        if c0 != ci: continue
        segs = sorted(segs + [[a0, min(b0, dur)]])
        merged = [segs[0]]
        for a, b in segs[1:]:
            if a <= merged[-1][1]: merged[-1][1] = max(merged[-1][1], b)
            else: merged.append([a, b])
        segs = merged
    for c0, a0, b0 in CUTS:                     # 指定された区間を切る
        if c0 != ci: continue
        new = []
        for a, b in segs:
            if b <= a0 or a >= b0: new.append([a, b])
            else:
                if a < a0: new.append([a, a0])
                if b > b0: new.append([b0, b])
        segs = new
    for a, b in segs: keep.append((ci, a, b))
    print(f"{c}: {dur:.1f}秒 → {sum(b - a for a, b in segs):.1f}秒（{len(segs)}区間）")

# 区間を1つずつ書き出してからつなげる（全部を1回で処理するとメモリが足りなくなった）
import os, tempfile
tmp = tempfile.mkdtemp(dir=os.path.dirname(os.path.abspath(out)))
snap = lambda x: round(x * FPS) / FPS          # 1コマ単位にそろえる
def render(src, a, b, seg):
    n = round((b - a) * FPS)                    # コマ数。音はちょうどその長さ（1コマ＝1600サンプル）
    f = (f"[0:v]trim=start={a:.4f},setpts=PTS-STARTPTS,fps={FPS},scale=1080:1920,setsar=1,trim=end_frame={n}[v];"
         f"[0:a]atrim=start={a:.4f},asetpts=PTS-STARTPTS,aresample=48000,apad,atrim=end_sample={n*1600}[a]")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-filter_complex', f, '-map', '[v]', '-map', '[a]',
                    '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p',
                    '-c:a', 'pcm_s16le', '-ac', '2', seg], check=True)
    return n / FPS
def swipe(prev_seg, next_seg, seg):
    # 前の区間の最後のコマと、次の区間の最初のコマを止めたまま、0.5秒で左へスライドさせる（音は無音）
    n = round(SW * FPS)
    f = (f"[0:v]reverse,trim=end_frame=1,setpts=PTS-STARTPTS,loop={n}:1:0,fps={FPS}[a];"
         f"[1:v]trim=end_frame=1,setpts=PTS-STARTPTS,loop={n}:1:0,fps={FPS}[b];"
         f"[a][b]xfade=transition=slideleft:duration={SW}:offset=0,trim=end_frame={n},format=yuv420p[v];"
         f"anullsrc=r=48000:cl=stereo,atrim=end_sample={n*1600}[s]")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', prev_seg, '-i', next_seg, '-filter_complex', f,
                    '-map', '[v]', '-map', '[s]', '-c:v', 'libx264', '-crf', '16', '-preset', 'medium',
                    '-c:a', 'pcm_s16le', seg], check=True)
lst, t0, swipes, prev_ci = [], 0.0, [], None
pending = None
for i, (ci, a, b) in enumerate(keep):
    seg = f"{tmp}/{i:03d}.mkv"
    d = render(clips[ci], snap(a), snap(b), seg)
    if pending is not None:                     # 前のクリップのあとにスワイプを入れる
        sw = f"{tmp}/{i:03d}_swipe.mkv"; swipe(pending, seg, sw)
        lst.append(sw); swipes.append((round(t0, 3), round(t0 + SW, 3))); t0 += SW; pending = None
    lst.append(seg); t0 += d
    last_of_clip = (i + 1 == len(keep)) or keep[i+1][0] != ci
    if last_of_clip and (ci + 1) in SWIPE and i + 1 < len(keep): pending = seg
with open(f"{tmp}/list.txt", 'w') as fh:
    for s in lst: fh.write(f"file '{s}'\n")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f"{tmp}/list.txt",
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], check=True)
for s in lst: os.remove(s)
os.remove(f"{tmp}/list.txt"); os.rmdir(tmp)
for a2, b2 in swipes: print(f"左スワイプ: {a2:.3f}〜{b2:.3f}秒（build.py の --blank に使う）")
tot = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out],
                           capture_output=True, text=True).stdout)
print(f"つなげた長さ: {tot:.1f}秒")
json.dump([{'clip': clips[ci], 'start': a, 'end': b} for ci, a, b in keep], open(out + '.cuts.json', 'w'), ensure_ascii=False, indent=1)
