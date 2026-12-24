# 1枚の画像から切り抜きマスクを作る（メモリを使い切らないように1枚ずつ別のプロセスで動かす）
# 使い方: U2NET_HOME=models python3 -I tools/bg_mask_hq.py 画像.png マスク.png [birefnet-portrait]（1枚約27秒。メモリを使い切るので1枚ずつ別のプロセスで）
import sys
from PIL import Image
from rembg import remove, new_session
s = new_session(sys.argv[3] if len(sys.argv) > 3 else 'birefnet-portrait')
remove(Image.open(sys.argv[1]).convert('RGB'), session=s, only_mask=True).save(sys.argv[2])
