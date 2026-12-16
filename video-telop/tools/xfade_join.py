# 2本の動画を、場面転換のトランジション（左スワイプなど）でつなげる
# 使い方: python3 xfade_join.py 前.mp4 後.mp4 出力.mp4 [長さ=0.5] [種類=slideleft]
#   slideleft：前の場面が左へ押し出され、次の場面が右から入ってくる（CapCutの左スワイプに近い）
# トランジションの間は2つの場面が重なるので、全体の長さはトランジションの長さ分だけ短くなる。
import sys, subprocess
a, b, out = sys.argv[1], sys.argv[2], sys.argv[3]
D = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5
KIND = sys.argv[5] if len(sys.argv) > 5 else 'slideleft'
dur = lambda p: float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                                     capture_output=True, text=True, check=True).stdout)
off = dur(a) - D
f = (f"[0:v][1:v]xfade=transition={KIND}:duration={D}:offset={off:.3f},format=yuv420p[v];"
     f"[0:a][1:a]acrossfade=d={D}[a]")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a, '-i', b, '-filter_complex', f, '-map', '[v]', '-map', '[a]',
                '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-c:a', 'aac', '-b:a', '192k',
                '-movflags', '+faststart', out], check=True)
print(f"トランジション: {off:.2f}秒から{D}秒 → 全体 {dur(out):.1f}秒")
