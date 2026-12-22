# 会社のオフィス風・駅の改札風の背景イラスト（1080x1920）
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H = 1080, 1920; FB = sys.argv[3]
def office(p):
    img = Image.new('RGB', (W, H), (232, 234, 236)); d = ImageDraw.Draw(img)
    for x in (60, 580):                                    # 窓とブラインド
        d.rectangle([x, 330, x+440, 1050], fill=(190, 222, 245), outline=(150, 155, 160), width=10)
        for y in range(345, 1040, 26): d.line([x+10, y, x+430, y], fill=(225, 232, 238), width=9)
    d.rectangle([0, 1150, W, H], fill=(200, 204, 208))    # 床
    for x in (40, 560):                                    # 机とモニター
        d.rectangle([x, 1180, x+480, 1215], fill=(170, 140, 110)); d.rectangle([x+20, 1215, x+40, 1500], fill=(120, 120, 125)); d.rectangle([x+440, 1215, x+460, 1500], fill=(120, 120, 125))
        d.rectangle([x+140, 1010, x+340, 1140], fill=(45, 48, 55)); d.rectangle([x+150, 1020, x+330, 1130], fill=(110, 160, 205)); d.rectangle([x+225, 1140, x+255, 1180], fill=(80, 80, 85))
    d.ellipse([930, 870, 1060, 1010], fill=(80, 150, 90)); d.rectangle([960, 1000, 1030, 1150], fill=(190, 120, 80))   # 観葉植物
    img.filter(ImageFilter.GaussianBlur(5)).save(p)
def station(p):
    img = Image.new('RGB', (W, H), (226, 228, 224)); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 300], fill=(70, 74, 82))                      # 天井
    d.rectangle([140, 330, 940, 470], fill=(30, 60, 120))               # 案内板
    f = ImageFont.truetype(FB, 80); d.text((540, 400), '改札口  Ticket Gates', font=ImageFont.truetype(FB, 64), fill='white', anchor='mm')
    d.rectangle([0, 1100, W, H], fill=(190, 186, 176))                  # 床
    for y in range(1100, H, 70): d.line([0, y, W, y], fill=(175, 170, 160), width=3)
    for x in range(-60, W, 270):                                         # 自動改札
        d.rectangle([x, 860, x+90, 1260], fill=(200, 204, 210), outline=(140, 145, 150), width=4)
        d.rectangle([x+10, 880, x+80, 930], fill=(60, 160, 90)); d.rectangle([x+90, 1000, x+190, 1030], fill=(230, 60, 60))
    img.filter(ImageFilter.GaussianBlur(5)).save(p)
office(sys.argv[1]); station(sys.argv[2])
