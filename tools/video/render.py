# 단답 시연 영상 렌더러 (1920x1080, 30fps)
# 사용: python3 render.py still <scene> <t>   -> stills/<scene>_<t>.jpg
#       python3 render.py scene <scene>       -> parts/<scene>.mp4
#       python3 render.py all                 -> 모든 장면 + 합치기 + 음악
import sys, os, math, json, random, glob, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1920, 1080, 30
ROOT = '/home/claude/video'
BG = (238, 240, 243); INK = (25, 31, 40); BLUE = (0, 84, 166); MUTED = (94, 102, 112); ORANGE = (224, 106, 24); GREEN = (34, 160, 90)
FONT = '/home/claude/brand/fonts/PretendardVariable.ttf'
_fc = {}
def F(size, w=500):
    k = (size, w)
    if k not in _fc:
        f = ImageFont.truetype(FONT, size); f.set_variation_by_axes([w]); _fc[k] = f
    return _fc[k]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def eio(x): x = clamp(x); return 0.5 - 0.5 * math.cos(math.pi * x)
def eback(x, s=1.6):
    x = clamp(x); x -= 1; return x * x * ((s + 1) * x + s) + 1
def prog(t, start, dur): return clamp((t - start) / dur)

def canvas(): return Image.new('RGBA', (W, H), BG + (255,))

# ---------- 글자 ----------
def text_layer(segs, size, w=600, tracking=0):
    """segs: [(text, color)] 한 줄을 RGBA 이미지로"""
    f = F(size, w)
    width = sum(f.getlength(s) for s, _ in segs) + tracking * sum(len(s) for s, _ in segs)
    asc, desc = f.getmetrics()
    im = Image.new('RGBA', (int(width) + 8, asc + desc + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x = 2
    for s, c in segs:
        if tracking:
            for ch in s:
                d.text((x, 2), ch, font=f, fill=c + (255,)); x += f.getlength(ch) + tracking
        else:
            d.text((x, 2), s, font=f, fill=c + (255,)); x += f.getlength(s)
    return im
_tc = {}
def T(segs, size, w=600, tracking=0):
    if isinstance(segs, str): segs = [(segs, INK)]
    k = (tuple(segs), size, w, tracking)
    if k not in _tc: _tc[k] = text_layer(segs, size, w, tracking)
    return _tc[k]

def put(cv, im, x, y, alpha=1.0, anchor='lt'):
    if alpha <= 0: return
    if anchor[0] == 'm': x -= im.width / 2
    if anchor[0] == 'r': x -= im.width
    if anchor[1] == 'm': y -= im.height / 2
    if alpha < 1:
        im = im.copy(); a = im.getchannel('A').point(lambda v: int(v * alpha)); im.putalpha(a)
    cv.alpha_composite(im, (int(round(x)), int(round(y))))

def rise(cv, segs, size, x, y, t, start, w=600, dist=36, dur=0.55, anchor='lt', tracking=0, out=None):
    p = eo(prog(t, start, dur))
    a = p
    if out is not None: a *= 1 - eio(prog(t, out, 0.35))
    put(cv, T(segs, size, w, tracking), x, y + dist * (1 - p), a, anchor)

def veil(cv, a, color=BG):
    if a <= 0: return
    cv.alpha_composite(Image.new('RGBA', (W, H), color + (int(255 * clamp(a)),)))

def pill(text, size=34, fg=INK, bg=(255, 255, 255), dot=None, padx=30, pady=16, w=600):
    t = T([(text, fg)], size, w)
    dw = (size * 0.5 + 12) if dot else 0
    im = Image.new('RGBA', (int(t.width + padx * 2 + dw), int(t.height + pady * 2)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); d.rounded_rectangle((0, 0, im.width - 1, im.height - 1), im.height // 2, fill=bg + (255,))
    if dot:
        r = size * 0.22; cy = im.height / 2; cx = padx + r
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=dot + (255,))
    im.alpha_composite(t, (int(padx + dw), int(pady - 4)))
    return im

def shadowed(im, blur=22, off=14, alpha=60):
    pad = blur * 2
    out = Image.new('RGBA', (im.width + pad * 2, im.height + pad * 2 + off), (0, 0, 0, 0))
    sh = Image.new('RGBA', out.size, (0, 0, 0, 0))
    m = im.getchannel('A').point(lambda v: v * alpha // 255)
    sh.paste((15, 20, 30, 255), (pad, pad + off), m)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(sh); out.alpha_composite(im, (pad, pad)); return out, pad

# ---------- 휴대폰 ----------
PH_H = 930
class Phone:
    def __init__(self, cap):
        self.frames = sorted(glob.glob(f'{ROOT}/cap/{cap}/*.jpg'))
        sw, sh = 720, 1600; bez, sb, R = 26, 56, 86
        pw, ph = sw + bez * 2, sh + sb + bez * 2
        s = PH_H / ph; self.s = s
        self.pw, self.ph = int(pw * s), int(ph * s)
        body = Image.new('RGBA', (pw, ph), (0, 0, 0, 0)); d = ImageDraw.Draw(body)
        d.rounded_rectangle((0, 0, pw - 1, ph - 1), R, fill=(24, 26, 30, 255))
        d.rounded_rectangle((3, 3, pw - 4, ph - 4), R - 3, outline=(80, 84, 92, 255), width=3)
        hole = Image.new('L', (pw, ph), 0); ImageDraw.Draw(hole).rounded_rectangle((bez, bez, bez + sw - 1, bez + sh + sb - 1), R - bez, fill=255)
        body.putalpha(Image.fromarray(np.minimum(np.array(body.getchannel('A')), 255 - np.array(hole))))
        # 상태 표시줄
        bar = Image.new('RGBA', (sw, sb), (255, 255, 255, 255)); bd = ImageDraw.Draw(bar)
        bd.text((40, 12), '9:41', font=F(28, 700), fill=INK)
        bd.rounded_rectangle((sw - 82, 18, sw - 40, 38), 5, outline=INK, width=3); bd.rectangle((sw - 78, 22, sw - 52, 34), fill=INK)
        for i in range(4): bd.rectangle((sw - 140 + i * 11, 36 - (i + 1) * 5, sw - 133 + i * 11, 36), fill=INK)
        bd.ellipse((sw // 2 - 14, 14, sw // 2 + 14, 42), fill=(10, 10, 12))
        self.bar = bar.resize((int(sw * s), int(sb * s)), Image.LANCZOS)
        self.body = body.resize((self.pw, self.ph), Image.LANCZOS)
        self.mask = hole.resize((self.pw, self.ph), Image.LANCZOS)
        self.scr = (int(sw * s), int(sh * s)); self.off = (int(bez * s), int((bez + sb) * s))
        sh_im = Image.new('RGBA', (self.pw + 120, self.ph + 140), (0, 0, 0, 0))
        ImageDraw.Draw(sh_im).rounded_rectangle((60, 80, 60 + self.pw, 80 + self.ph), int(R * s), fill=(15, 20, 30, 70))
        self.shadow = sh_im.filter(ImageFilter.GaussianBlur(28))
        self._cache = {}
    def image(self, t):
        i = int(clamp(t * 15, 0, len(self.frames) - 1))
        if i in self._cache: return self._cache[i]
        scr = Image.open(self.frames[i]).convert('RGB').resize(self.scr, Image.LANCZOS)
        full = Image.new('RGBA', (self.pw, self.ph), (255, 255, 255, 0))
        inner = Image.new('RGBA', (self.pw, self.ph), (255, 255, 255, 255))
        inner.paste(self.bar, (self.off[0], self.off[1] - self.bar.height)); inner.paste(scr, self.off)
        full.paste(inner, (0, 0), self.mask); full.alpha_composite(self.body)
        self._cache = {i: full}
        return full
    def draw(self, cv, t, cx, top, alpha=1.0):
        im = self.image(t)
        put(cv, self.shadow, cx - self.pw / 2 - 60, top - 80 + 10, alpha)
        put(cv, im, cx - self.pw / 2, top, alpha)

# ---------- 장면 1: 에타 질문 카드 ----------
class S1:
    dur = 7.0
    def __init__(self):
        rnd = random.Random(7)
        files = sorted(glob.glob('/home/claude/dku-info-navi/data/private/cards/*.png')); rnd.shuffle(files)
        self.cards = []
        N = len(files)
        for i, f in enumerate(files):
            im = Image.open(f).convert('RGBA'); s = rnd.uniform(0.36, 0.44)
            im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
            im = im.rotate(rnd.uniform(-7, 7), resample=Image.BICUBIC, expand=True)
            x = rnd.uniform(-120, W - im.width + 120); y = rnd.uniform(-90, H - im.height + 90)
            if i < 6:  # 처음 몇 장은 가운데 근처에
                x = W / 2 - im.width / 2 + rnd.uniform(-420, 420); y = H / 2 - im.height / 2 + rnd.uniform(-220, 220)
            t0 = 0.25 + 5.0 * (i / N) ** 0.5
            self.cards.append((t0, im, x, y))
    def frame(self, t):
        cv = canvas()
        for t0, im, x, y in self.cards:
            if t < t0: break
            p = prog(t, t0, 0.32)
            if p < 1:
                s = 0.86 + 0.14 * eback(p)
                sm = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BILINEAR)
                put(cv, sm, x + (im.width - sm.width) / 2, y + (im.height - sm.height) / 2, clamp(p * 3))
            else:
                cv.alpha_composite(im, (int(x), int(y)))
        v = eio(prog(t, 5.2, 0.6)) * 0.88
        veil(cv, v, (246, 247, 249))
        rise(cv, [('2026년 2학기 · 에브리타임 단국대 게시판', MUTED)], 40, W / 2, 300, t, 5.35, 500, anchor='mt')
        rise(cv, [('“어디서 봐요?”', INK)], 150, W / 2, 380, t, 5.5, 800, anchor='mt', tracking=-4)
        n = int(round(112 * eo(prog(t, 5.8, 0.9))))
        rise(cv, [('95일 동안 ', INK), (f'{n}번', BLUE)], 72, W / 2, 610, t, 5.75, 700, anchor='mt')
        return cv

# ---------- 장면 2: 정보는 있는데 ----------
CH = ['포털', '웹정보시스템', '영웅스토리', 'e-Campus', '학과 홈페이지', '단버스 앱', '총학 인스타', '근로 출근부 앱']
class S2:
    dur = 5.0
    def __init__(self):
        rnd = random.Random(3)
        spots = [(1180, 250), (1560, 300), (1300, 420), (1660, 470), (1150, 590), (1500, 640), (1260, 790), (1620, 820)]
        self.chips = []
        for i, (c, (x, y)) in enumerate(zip(CH, spots)):
            im, pad = shadowed(pill(c, 40, INK, (255, 255, 255), None, 34, 20, 600), 18, 10, 40)
            self.chips.append((im, pad, x, y, rnd.uniform(0, 6.28), 1.3 + i * 0.12))
    def frame(self, t):
        cv = canvas(); out = self.dur - 0.4
        rise(cv, '정보는 있는데,', 112, 150, 330, t, 0.15, 700, out=out)
        rise(cv, [('찾을 수가 ', INK), ('없어요.', BLUE)], 112, 150, 470, t, 0.75, 750, out=out)
        rise(cv, [('질문에 나온 정보 창구만 ', MUTED), ('8곳', INK)], 42, 152, 660, t, 2.2, 500, out=out)
        for im, pad, x, y, ph, st in self.chips:
            p = eback(prog(t, st, 0.45))
            fl = 10 * math.sin(t * 1.4 + ph)
            a = clamp(prog(t, st, 0.2)) * (1 - eio(prog(t, out, 0.35)))
            s = 0.8 + 0.2 * p
            sm = im if s >= 0.999 else im.resize((int(im.width * s), int(im.height * s)), Image.BILINEAR)
            put(cv, sm, x - sm.width / 2, y - sm.height / 2 + fl, a)
        return cv

# ---------- 장면 3: 로고 ----------
LOGO = {n: Image.open(f'{ROOT}/{n}.png').convert('RGBA') for n in ['route', 'dot', 'wm']}
def logo_parts(u):
    k = 8.0
    return {n: im.resize((int(im.width * u / k), int(im.height * u / k)), Image.LANCZOS) for n, im in LOGO.items()}
class S3:
    dur = 4.4
    def __init__(self):
        self.u = 2.1; self.p = logo_parts(self.u)
        self.cx_u = (-181.0 + 238.7) / 2; self.cy = 420
    def X(self, xu): return W / 2 + (xu - self.cx_u) * self.u
    def Y(self, yu): return self.cy + (yu - 50) * self.u
    def frame(self, t):
        cv = canvas(); u = self.u; out = self.dur - 0.35
        fade = 1 - eio(prog(t, out, 0.35))
        # ㄷ 경로 그리기
        pts = [(-68.7, 1.5), (-167.0, 1.5), (-167.0, 92.8), (-117.8, 92.8)]
        seg = [math.dist(pts[i], pts[i + 1]) for i in range(3)]; total = sum(seg)
        L = total * eio(prog(t, 0.15, 0.95)) + (40 if t > 1.1 else 0)
        if L > 0:
            rimg = self.p['route']; ox, oy = self.X(-182), self.Y(-15)
            m = Image.new('L', rimg.size, 0); d = ImageDraw.Draw(m)
            acc = 0; cur = [pts[0]]
            for i in range(3):
                if acc + seg[i] <= L: cur.append(pts[i + 1]); acc += seg[i]
                else:
                    r = (L - acc) / seg[i]; a, b = pts[i], pts[i + 1]
                    cur.append((a[0] + (b[0] - a[0]) * r, a[1] + (b[1] - a[1]) * r)); break
            px = [((x + 182) * u, (y + 15) * u) for x, y in cur]
            wpx = int(36 * u)
            d.line(px, fill=255, width=wpx, joint='curve')
            for q in (px[0], px[-1]): d.ellipse((q[0] - wpx / 2, q[1] - wpx / 2, q[0] + wpx / 2, q[1] + wpx / 2), fill=255)
            if t > 1.15: m = Image.new('L', rimg.size, 255)
            r2 = rimg.copy(); r2.putalpha(Image.fromarray((np.array(rimg.getchannel('A')).astype(np.uint16) * np.array(m) // 255).astype(np.uint8)))
            put(cv, r2, ox, oy, fade)
        # 답(점) 떨어지기
        pd = prog(t, 1.0, 0.5)
        if pd > 0:
            dy = -70 * (1 - eback(pd, 2.2))
            put(cv, self.p['dot'], self.X(-182), self.Y(-15) + dy * u, clamp(pd * 4) * fade)
        pw_ = eo(prog(t, 1.35, 0.6))
        put(cv, self.p['wm'], self.X(0) + 50 * (1 - pw_), self.Y(-15), pw_ * fade)
        rise(cv, [('단', BLUE), ('국대에 대한 모든 ', INK), ('답', BLUE), ('은 여기서!', INK)], 70, W / 2, 720, t, 2.0, 700, anchor='mt', out=out)
        rise(cv, [('Ask ', MUTED), ('Dan', BLUE), (' — every Dankook ', MUTED), ('answer', BLUE), (', right here.', MUTED)], 38, W / 2, 830, t, 2.4, 600, anchor='mt', out=out)
        return cv

# ---------- 장면 4~6: 휴대폰 시연 ----------
class PhoneScene:
    def __init__(self, cap, dur, side, texts, lag=0.35):
        self.ph = Phone(cap); self.dur = dur; self.side = side; self.texts = texts; self.lag = lag
    def frame(self, t):
        cv = canvas(); out = self.dur - 0.35
        cx = 1330 if self.side == 'right' else 590
        p = eo(prog(t, 0.0, 0.6)); fade = 1 - eio(prog(t, out, 0.35))
        self.ph.draw(cv, max(0, t - self.lag), cx, 75 + 110 * (1 - p), p * fade)
        tx = 150 if self.side == 'right' else 1050
        for item in self.texts:
            segs, size, y, st, w = item[:5]
            if callable(segs): segs = segs(t)
            rise(cv, segs, size, tx, y, t, st, w, out=out)
        return cv

def S4():
    return PhoneScene('route', 10.2, 'right', [
        ([('묻는 순간,', INK)], 104, 300, 0.45, 700),
        ([('경로', BLUE), ('로 답해요', INK)], 104, 440, 0.85, 750),
        ([('포털일까 웹정보일까 헤매지 않게', MUTED)], 40, 620, 1.6, 500),
        ([('몇 번째 메뉴인지 정거장처럼 이어 보여줘요', MUTED)], 40, 676, 1.75, 500),
        ([('● ', GREEN), ('공식 확인   ', INK), ('↗ ', BLUE), ('바로가기   ', INK), ('· ', MUTED), ('담당 부서', INK)], 38, 790, 5.2, 600),
    ])
def S5():
    return PhoneScene('check', 6.4, 'left', [
        ([('모르면,', INK)], 104, 300, 0.45, 700),
        ([('모른다고', ORANGE), (' 해요', INK)], 104, 440, 0.85, 750),
        ([('공식 페이지에 경로가 없는 8개는', MUTED)], 40, 620, 1.6, 500),
        ([('● ', ORANGE), ('확인 필요', INK), ('와 담당 부서를 알려줘요', MUTED)], 40, 676, 1.75, 500),
    ])
def S6():
    return PhoneScene('english', 7.0, 'right', [
        ([('Ask ', INK), ('Dan', BLUE)], 140, 270, 0.45, 750),
        ([('Every Dankook answer, right here.', INK)], 48, 470, 0.9, 600),
        ([('영어로 물으면 화면도, 메뉴 이름도 영어로', MUTED)], 40, 620, 1.6, 500),
        ([('외국인 유학생도 같은 경로를 찾아요', MUTED)], 40, 676, 1.75, 500),
    ])

# ---------- 장면 7: AI 원칙 ----------
class S7:
    dur = 5.6
    def __init__(self):
        steps = [('학생 질문', '한국어 · English', INK), ('키워드 검색', '확실하면 바로 답', INK), ('AI (Gemini)', '애매한 질문만', BLUE), ('공식 경로 34개', '목록 밖 답은 버려요', INK)]
        self.boxes = []
        for i, (a, b, c) in enumerate(steps):
            bw, bh = 340, 190
            im = Image.new('RGBA', (bw, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
            hl = (i == 2)
            d.rounded_rectangle((0, 0, bw - 1, bh - 1), 28, fill=(BLUE if hl else (255, 255, 255)) + (255,))
            ta = T([(a, (255, 255, 255) if hl else c)], 46, 700); tb = T([(b, (220, 232, 248) if hl else MUTED)], 32, 500)
            im.alpha_composite(ta, ((bw - ta.width) // 2, 42)); im.alpha_composite(tb, ((bw - tb.width) // 2, 112))
            sh, pad = shadowed(im, 18, 10, 35); self.boxes.append((sh, pad))
    def frame(self, t):
        cv = canvas(); out = self.dur - 0.35; fade = 1 - eio(prog(t, out, 0.35))
        rise(cv, [('AI는 ', INK), ('고르기만', BLUE), (', 지어내지 않아요', INK)], 84, W / 2, 210, t, 0.2, 750, anchor='mt', out=out)
        x0, gap, y = 150, 100, 450
        for i, (im, pad) in enumerate(self.boxes):
            st = 0.7 + i * 0.4; p = eo(prog(t, st, 0.45))
            x = x0 + i * (340 + gap)
            put(cv, im, x - pad, y - pad + 40 * (1 - p), p * fade)
            if i < 3:
                pa = eio(prog(t, st + 0.25, 0.35))
                if pa > 0:
                    d = ImageDraw.Draw(cv); ax = x + 340 + 18; ay = y + 95; L = (gap - 36) * pa
                    col = MUTED + (int(255 * fade),)
                    d.line((ax, ay, ax + L, ay), fill=col, width=6)
                    if pa > 0.9: d.polygon([(ax + L + 6, ay), (ax + L - 12, ay - 12), (ax + L - 12, ay + 12)], fill=col)
        rise(cv, [('경로가 없는 질문은 ', MUTED), ('못 찾은 질문', INK), ('으로 모아 다음 업데이트에 반영해요', MUTED)], 40, W / 2, 790, t, 2.6, 500, anchor='mt', out=out)
        return cv

# ---------- 장면 8: 숫자 ----------
class S8:
    dur = 4.6
    def frame(self, t):
        cv = canvas(); out = self.dur - 0.35
        p = eo(prog(t, 0.3, 1.5))
        vals = [(f'{round(112 * p)}', '건', "에타 '어디서 봐요?' 질문"), (f'{round(34 * p)}', '개', '공식 경로 카드'),
                (f'{93.8 * p:.1f}', '%', '실제 질문 연결률'), (f'{round(12 * p)}/12', '', '영어 질문 정답')]
        cw = 420; x0 = (W - cw * 4) / 2
        for i, (v, unit, lab) in enumerate(vals):
            cx = x0 + cw * i + cw / 2; st = 0.15 + i * 0.12
            rise(cv, [(v, BLUE if i == 2 else INK), (unit, MUTED)], 120, cx, 380, t, st, 700, anchor='mt', out=out)
            rise(cv, [(lab, MUTED)], 36, cx, 560, t, st + 0.1, 500, anchor='mt', out=out)
        return cv

# ---------- 장면 9: 끝 ----------
class S9:
    dur = 4.8
    def __init__(self):
        self.u = 1.55; self.p = logo_parts(self.u); self.cx_u = (-181.0 + 238.7) / 2
    def frame(self, t):
        cv = canvas(); u = self.u
        a = eo(prog(t, 0.1, 0.6)); y0 = 300 + 20 * (1 - a)
        X = lambda xu: W / 2 + (xu - self.cx_u) * u
        for n, xo in [('route', -182), ('dot', -182), ('wm', 0)]:
            put(cv, self.p[n], X(xo), y0 + (-15 - 50) * u + 60, a)
        rise(cv, [('단', BLUE), ('국대에 대한 모든 ', INK), ('답', BLUE), ('은 여기서!', INK)], 64, W / 2, 560, t, 0.5, 700, anchor='mt')
        rise(cv, [('Ask Dan — every Dankook answer, right here.', MUTED)], 34, W / 2, 660, t, 0.75, 500, anchor='mt')
        rise(cv, [('2026 CTL Membership 역량 공모전 「AI로 바꾸는 단국 라이프」', MUTED)], 30, W / 2, 860, t, 1.1, 500, anchor='mt')
        rise(cv, [('만든 사람 ', MUTED), ('D0nghyeon-Kang', INK), ('  ·  github.com/D0nghyeon-Kang', MUTED)], 30, W / 2, 910, t, 1.25, 500, anchor='mt')
        veil(cv, eio(prog(t, self.dur - 0.6, 0.6)), BG)
        return cv

SCENES = {'s1': S1, 's2': S2, 's3': S3, 's4': S4, 's5': S5, 's6': S6, 's7': S7, 's8': S8, 's9': S9}
ORDER = ['s1', 's2', 's3', 's4', 's5', 's6', 's7', 's8', 's9']

def build(name):
    s = SCENES[name](); return s

def still(name, t):
    s = build(name); os.makedirs(f'{ROOT}/stills', exist_ok=True)
    p = f'{ROOT}/stills/{name}_{t}.jpg'; s.frame(float(t)).convert('RGB').save(p, quality=90); print(p)

def render_scene(name):
    s = build(name); os.makedirs(f'{ROOT}/parts', exist_ok=True)
    tmp = f'{ROOT}/parts/{name}.tmp.mp4'; final = f'{ROOT}/parts/{name}.mp4'
    n = int(round(s.dur * FPS))
    pr = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS), tmp], stdin=subprocess.PIPE)
    for i in range(n):
        pr.stdin.write(s.frame(i / FPS).convert('RGB').tobytes())
    pr.stdin.close()
    if pr.wait() == 0: os.replace(tmp, final); print('ok', name, n)
    else: raise SystemExit('ffmpeg failed ' + name)

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'still':
        for t in sys.argv[3:]: still(sys.argv[2], t)
    elif cmd == 'scene':
        for n in sys.argv[2:]: render_scene(n)
    elif cmd == 'durations':
        print({n: build(n).dur for n in ORDER})
