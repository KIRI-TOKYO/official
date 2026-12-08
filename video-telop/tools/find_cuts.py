# 前の音声の一部が、あとでカットされた音声のどこにあるかを調べる（ずれの秒数と一致度を表示）
# 使い方: python3 find_cuts.py 前の音声 カット後の音声 秒 秒 秒 ...
# ずれが変わる所の前後を細かく調べると、カットされた区間がわかる
import sys, subprocess, numpy as np
SR=8000
def load(p):
    pcm=subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','1','-ar',str(SR),'-f','s16le','-'],capture_output=True,check=True).stdout
    return np.frombuffer(pcm,np.int16).astype(np.float32)
A,B=load(sys.argv[1]),load(sys.argv[2])
def find(t, guess, rad=25, L=2.0):
    a=A[int(t*SR):int((t+L)*SR)]; a=a-a.mean()
    lo=max(0,int((t+guess-rad)*SR)); hi=min(len(B),int((t+guess+rad+L)*SR))
    b=B[lo:hi]
    n=len(b)+len(a); N=1<<int(np.ceil(np.log2(n)))
    c=np.fft.irfft(np.fft.rfft(b,N)*np.conj(np.fft.rfft(a,N)),N)[:len(b)-len(a)]
    # 正規化
    cs=np.concatenate([[0],np.cumsum(b**2)]); en=np.sqrt(cs[len(a):len(a)+len(c)]-cs[:len(c)])*np.linalg.norm(a)+1e-9
    r=c/en; k=int(np.argmax(r))
    return (lo+k)/SR - t, float(r[k])
for t in [float(x) for x in sys.argv[3:]]:
    o,r=find(t,-6)
    print(f"{t:8.1f}  ずれ {o:+.2f}  一致 {r:.2f}")
