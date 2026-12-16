# 2本の動画を、場面転換のトランジション（左スワイプなど）でつなげる
# 使い方: python3 xfade_join.py 前.mp4 後.mp4 出力.mp4 [長さ=0.5] [種類=slideleft]
#   前.mp4 に「時間:秒」と書くと、1本の動画のその時間までを前、そこからを後として使う（後.mp4 に「-」）
#   セリフにかからないように、前の最後と後の最初の映像を0.35秒ずつ止めて、その間にトランジションする
#   slideleft：前の場面が左へ押し出され、次の場面が右から入ってくる（CapCutの左スワイプに近い）
# トランジションの間は2つの場面が重なるので、全体の長さはトランジションの長さ分だけ短くなる。
import sys, subprocess
a, b, out = sys.argv[1], sys.argv[2], sys.argv[3]
HOLD = 0.35
D = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5
KIND = sys.argv[5] if len(sys.argv) > 5 else 'slideleft'
dur = lambda p: float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                                     capture_output=True, text=True, check=True).stdout)
if b == '-':                       # 1本の動画を「時間」で前と後に分ける
    src, cut = a.rsplit(':', 1); cut = float(cut)
    ina, inb = ['-t', f'{cut:.3f}', '-i', src], ['-ss', f'{cut:.3f}', '-i', src]
    adur = cut
else:
    ina, inb, adur = ['-i', a], ['-i', b], dur(a)
off = adur + HOLD - D
f = (f"[0:v]tpad=stop_mode=clone:stop_duration={HOLD}[va];[1:v]tpad=start_mode=clone:start_duration={HOLD}[vb];"
     f"[va][vb]xfade=transition={KIND}:duration={D}:offset={off:.3f},format=yuv420p[v];"
     f"[0:a]apad=pad_dur={HOLD}[aa];[1:a]adelay={int(HOLD*1000)}:all=1[ab];[aa][ab]acrossfade=d={D}[a]")
subprocess.run(['ffmpeg', '-v', 'error', '-y', *ina, *inb, '-filter_complex', f, '-map', '[v]', '-map', '[a]',
                '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-c:a', 'aac', '-b:a', '192k',
                '-movflags', '+faststart', out], check=True)
print(f"トランジション: {off:.3f}秒から{D}秒（そこまでの長さ {adur:.3f}秒） → 全体 {dur(out):.2f}秒")
