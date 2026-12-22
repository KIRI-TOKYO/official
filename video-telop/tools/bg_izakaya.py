# 居酒屋風の背景イラストを描く（1080x1920）
import sys, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H = 1080, 1920; F = sys.argv[2]
img = Image.new('RGB', (W, H), (120, 72, 40)); d = ImageDraw.Draw(img)
random.seed(3)
for x in range(0, W, 90):                       # 木の板の壁
    c = random.randint(-14, 14); d.rectangle([x, 0, x+88, H], fill=(128+c, 78+c, 44+c))
    for _ in range(6):
        y = random.randint(0, H); d.line([x+5, y, x+83, y+random.randint(-8, 8)], fill=(110+c, 64+c, 34+c), width=2)
d.rectangle([0, 1250, W, H], fill=(78, 44, 24))  # カウンター
d.rectangle([0, 1235, W, 1262], fill=(160, 104, 60))
f = ImageFont.truetype(F, 54)
menu = ['ビール', '枝豆', '焼き鳥', '梅酒', 'ハイボール', '冷奴']   # 短冊のメニュー
for i, t in enumerate(menu):
    x = 70 + i * 160; d.rectangle([x, 470, x+110, 1000], fill=(246, 238, 214), outline=(200, 180, 140), width=3)
    for j, ch in enumerate(t):
        if ch == 'ー': ch = '｜'
        d.text((x+55, 530+j*70), ch, font=f, fill=(40, 30, 25), anchor='mm')
for cx in (170, 910):                            # ちょうちん
    d.line([cx, 0, cx, 120], fill=(40, 30, 20), width=6)
    d.ellipse([cx-115, 120, cx+115, 420], fill=(214, 40, 34))
    for k in range(1, 6): d.arc([cx-115, 120+k*4, cx+115, 420-k*4], 0, 360, fill=(170, 26, 22), width=2)
    d.rectangle([cx-70, 110, cx+70, 135], fill=(30, 25, 20)); d.rectangle([cx-70, 405, cx+70, 430], fill=(30, 25, 20))
    d.text((cx, 272), '酒', font=ImageFont.truetype(F, 120), fill=(255, 245, 230), anchor='mm')
img = img.filter(ImageFilter.GaussianBlur(5))     # 少しぼかして、人が目立つように
img.save(sys.argv[1])
