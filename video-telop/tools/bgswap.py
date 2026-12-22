# 人を切り抜いて背景を入れかえる（MediaPipe の人物セグメンテーション。モデルは setup.sh が models/ に入れる）
# 使い方: python3 -I tools/bgswap.py models/selfie_multiclass.tflite 入力.mp4 出力.mp4 開始秒 長さ秒 区間:背景 ...（背景は画像 か #RRGGBB。例 0-9.4:bg.png 9.4-99:#DCEEF8）
import sys, subprocess, numpy as np
import mediapipe as mp
from PIL import Image, ImageFilter
mdl, inp, out, ss, dur = sys.argv[1:6]; W, H = 1080, 1920; segs = []
for a in sys.argv[6:]:
    r, bg = a.split(':', 1); s, e = map(float, r.split('-'))
    if bg.startswith('#'): arr = np.full((H, W, 3), [int(bg[i:i+2], 16) for i in (1, 3, 5)], np.float32)
    else: arr = np.asarray(Image.open(bg).convert('RGB').resize((W, H)), np.float32)
    segs.append((s, e, arr))
V = mp.tasks.vision
seg = V.ImageSegmenter.create_from_options(V.ImageSegmenterOptions(
    base_options=mp.tasks.BaseOptions(model_asset_path=mdl), running_mode=V.RunningMode.VIDEO, output_confidence_masks=True))
rd = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', ss, '-t', dur, '-i', inp, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                       '-ss', ss, '-t', dur, '-i', inp, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p',
                       '-c:a', 'aac', '-b:a', '192k', '-shortest', out], stdin=subprocess.PIPE)
i = 0; t0 = float(ss); prev = None
while True:
    buf = rd.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    t = t0 + i / 30
    bg = next((b for s, e, b in segs if s <= t < e), None)
    if bg is None: o = fr
    else:
        res = seg.segment_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(fr)), int(i * 1000 / 30))
        a = 1 - np.squeeze(np.asarray(res.confidence_masks[0].numpy_view(), np.float32))
        sk = sum(np.squeeze(np.asarray(res.confidence_masks[k].numpy_view(), np.float32)) for k in (2, 3, 4, 5))
        KEEP = np.asarray(Image.fromarray((np.clip(sk, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) / 255
        m = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(2))
        al = np.asarray(m, np.float32) / 255
        al = np.clip((al - 0.45) / 0.35, 0, 1)                 # ふちをはっきりさせる
        # 壁と同じ色の所は背景にする（白い三角巾の上の壁が残ったため）。壁の色は、行ごとに左右の端から取る
        f32 = fr.astype(np.float32)
        wall = np.median(np.concatenate([f32[:, :40], f32[:, -40:]], 1), 1)[:, None, :]
        dist = np.sqrt(((f32 - wall) ** 2).sum(2))
        al = np.minimum(al, np.clip((dist - 8) / 18, 0, 1) + KEEP)
        if prev is not None: al = 0.6 * al + 0.4 * prev         # ちらつきをおさえる
        prev = al; al = al[..., None]
        o = (fr * al + bg * (1 - al)).astype(np.uint8)
    wr.stdin.write(o.tobytes()); i += 1
    if i % 90 == 0: print(i, 'frames', flush=True)
wr.stdin.close(); wr.wait()
