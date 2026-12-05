# 유튜브 썸네일 1280x720
import sys; sys.path.insert(0, '/home/claude/video')
import render as R
from PIL import Image, ImageDraw, ImageFilter
import random, glob

W, H = 1280, 720
cv = Image.new('RGBA', (W, H), R.BG + (255,))
# 왼쪽 배경: 흐린 에타 카드 더미
rnd = random.Random(11)
files = sorted(glob.glob('/home/claude/dku-info-navi/data/private/cards/*.png')); rnd.shuffle(files)
layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
for f in files[:26]:
    im = Image.open(f).convert('RGBA'); s = rnd.uniform(0.26, 0.32)
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS).rotate(rnd.uniform(-8, 8), resample=Image.BICUBIC, expand=True)
    layer.alpha_composite(im, (int(rnd.uniform(-120, 640)), int(rnd.uniform(-60, 640))))
layer = layer.filter(ImageFilter.GaussianBlur(2.2))
cv.alpha_composite(layer)
# 왼쪽에서 오른쪽으로 바탕색이 덮이는 그라데이션
g = Image.new('L', (W, 1))
for x in range(W): g.putpixel((x, 0), int(255 * min(1, max(0, (x - 120) / 560)) * 0.0 + 150))
veil = Image.new('RGBA', (W, H), R.BG + (0,)); veil.putalpha(g.resize((W, H)))
cv.alpha_composite(veil)

def T(segs, size, w=800): return R.text_layer(segs, size, w, 0)
# 큰 글씨
cv.alpha_composite(T([('“어디서 봐요?”', R.INK)], 112, 850), (58, 150))
cv.alpha_composite(T([('이제 ', R.INK), ('단답', R.BLUE), ('에게', R.INK)], 112, 850), (64, 300))
chip = R.pill('에타 질문 112건 → 경로 카드로', 34, (255, 255, 255), R.BLUE, None, 30, 16, 700)
cv.alpha_composite(chip, (66, 478))
cv.alpha_composite(T([('Ask ', R.MUTED), ('Dan', R.BLUE), (' · 한/영 AI 도우미', R.MUTED)], 34, 600), (70, 580))

# 오른쪽 휴대폰 (경로 카드 장면)
R.PH_H = 700
ph = R.Phone('route')
frames = ph.frames
ph_img = ph.image(105 / 15)  # 경로 카드가 보이는 순간
sh = ph.shadow
cv.alpha_composite(sh, (int(1010 - ph.pw / 2 - 60), 10))
cv.alpha_composite(ph_img, (int(1010 - ph.pw / 2), 30))
# 오른쪽 위 로고
parts = R.logo_parts(0.62)
x0, y0 = 1048, 640
for n, xo in [('route', -182), ('dot', -182), ('wm', 0)]:
    pass
cv = cv.convert('RGB')
cv.save('/home/claude/video/thumbnail.jpg', quality=92)
print('ok')
