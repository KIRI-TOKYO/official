# bgswap_rembg.py の --wallfix で使う。
# isnet のマスクに「壁の色ではない所」を足す（動いて透けた手やお茶をもどす）
import numpy as np
from scipy import ndimage
def wall_fill(f, m):
    H, W = m.shape; sm = 8
    fs = f[::sm, ::sm]; ms = m[::sm, ::sm]
    yy, xx = np.mgrid[0:fs.shape[0], 0:fs.shape[1]]; yy = yy / fs.shape[0]; xx = xx / fs.shape[1]
    A = np.stack([np.ones_like(xx), xx, yy, xx*yy, xx**2, yy**2], -1).reshape(-1, 6)
    sel = (ms < 0.03).reshape(-1)
    fit = np.zeros_like(fs)
    for c in range(3):
        coef, *_ = np.linalg.lstsq(A[sel], fs[..., c].reshape(-1)[sel], rcond=None)
        fit[..., c] = (A @ coef).reshape(fs.shape[:2])
    d = np.abs(fs - fit).max(-1)
    fg = np.clip((d - 22) / 20, 0, 1)
    fg = ndimage.binary_opening(fg > 0.5, iterations=2) * fg      # 小さな点は消す
    lab, n = ndimage.label(fg > 0.3)
    if n:
        body = ndimage.binary_dilation(ms > 0.5, iterations=3)
        keep = np.zeros(n + 1, bool); keep[np.unique(lab[body & (lab > 0)])] = True   # 体につながっている所だけ
        fg = fg * keep[lab]
    fg = ndimage.gaussian_filter(fg, 1)
    fg = np.asarray(__import__('PIL').Image.fromarray((fg * 255).astype(np.uint8)).resize((W, H), 2), np.float32) / 255
    return np.maximum(m, fg)
