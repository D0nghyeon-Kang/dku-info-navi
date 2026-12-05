# 단답 시연 영상 v2 (2026-12-05): 포털 길잡이 + 학우 테스트 결과
# 사용: python3 render2.py still <scene> <t...> | scene <names...> | all
import sys, os, subprocess, math
sys.path.insert(0, '/home/claude/video')
import render as R
from render import *  # noqa

# ---------- 장면 2: 정보는 있는데 (사이트 이름 갱신) ----------
CH2 = ['단국대 홈페이지', '포털', '웹정보시스템', 'e-Campus', '영웅스토리', '대학일자리+센터', '도서관', '생활관']
class S2b(S2):
    def __init__(self):
        import random
        rnd = random.Random(3)
        spots = [(1180, 250), (1560, 300), (1300, 420), (1660, 470), (1150, 590), (1500, 640), (1260, 790), (1620, 820)]
        self.chips = []
        for i, (c, (x, y)) in enumerate(zip(CH2, spots)):
            im, pad = shadowed(pill(c, 40, INK, (255, 255, 255), None, 34, 20, 600), 18, 10, 40)
            self.chips.append((im, pad, x, y, rnd.uniform(0, 6.28), 1.3 + i * 0.12))
    def frame(self, t):
        cv = canvas(); out = self.dur - 0.4
        rise(cv, '정보는 있는데,', 112, 150, 330, t, 0.15, 700, out=out)
        rise(cv, [('찾을 수가 ', INK), ('없어요.', BLUE)], 112, 150, 470, t, 0.75, 750, out=out)
        rise(cv, [('경로가 시작되는 사이트만 ', MUTED), ('11곳', INK)], 42, 152, 660, t, 2.2, 500, out=out)
        for im, pad, x, y, ph, st in self.chips:
            p = eback(prog(t, st, 0.45)); fl = 10 * math.sin(t * 1.4 + ph)
            a = clamp(prog(t, st, 0.2)) * (1 - eio(prog(t, out, 0.35))); s = 0.8 + 0.2 * p
            sm = im if s >= 0.999 else im.resize((int(im.width * s), int(im.height * s)), Image.BILINEAR)
            put(cv, sm, x - sm.width / 2, y - sm.height / 2 + fl, a)
        return cv

# ---------- 장면 3: 로고 (새 한 줄 소개) ----------
class S3b(S3):
    def frame(self, t):
        cv = S3.frame(self, t) if False else None
        cv = canvas(); u = self.u; out = self.dur - 0.35
        # 원래 S3 그리기에서 아래 두 줄만 바꿔요
        base = S3.frame(self, min(t, 1.99))  # 로고 애니메이션 (글자 전)
        cv = base
        rise(cv, [('신입생도 헤매지 않는 ', INK), ('단국대 포털 길잡이', BLUE)], 66, W / 2, 720, t, 2.0, 700, anchor='mt', out=out)
        rise(cv, [('편하게 물으면, 그 화면까지 바로', MUTED)], 40, W / 2, 828, t, 2.4, 500, anchor='mt', out=out)
        if t > self.dur - 0.35: veil(cv, eio(prog(t, self.dur - 0.35, 0.35)))
        return cv

# ---------- 휴대폰 장면 ----------
def G():
    return PhoneScene('guide', 9.2, 'right', [
        ([('처음이라면,', INK)], 104, 290, 0.45, 700),
        ([('어디서 ', INK), ('뭘 하는지', BLUE), ('부터', INK)], 96, 430, 0.85, 750),
        ([('홈페이지 · 포털 · 웹정보 · e-Campus …', MUTED)], 40, 610, 1.6, 500),
        ([('9개 사이트가 각각 무엇을 하는 곳인지 한 줄로', MUTED)], 40, 666, 1.75, 500),
    ])
def RT():
    return PhoneScene('route2', 11.2, 'left', [
        ([('편하게 물으면,', INK)], 100, 290, 0.45, 700),
        ([('경로', BLUE), ('로 답해요', INK)], 104, 430, 0.85, 750),
        ([('메뉴 이름을 몰라도 AI가 맞는 경로를 골라요', MUTED)], 40, 610, 1.6, 500),
        ([('단계 이름을 누르면 ', MUTED), ('그 화면이 바로', INK), (' 열려요', MUTED)], 40, 666, 1.75, 500),
        ([('● ', GREEN), ('공식 확인   ', INK), ('↗ ', BLUE), ('단계마다 바로가기', INK)], 38, 790, 6.0, 600),
    ])
def ST():
    return PhoneScene('stuck', 12.0, 'right', [
        ([('막혀도,', INK)], 104, 290, 0.45, 700),
        ([('다시 ', INK), ('설명하지 않게', BLUE)], 96, 430, 0.85, 750),
        ([('‘여기서 막혔어요’ → 막힌 단계와 이유만 고르면', MUTED)], 40, 610, 1.6, 500),
        ([('어디까지 했는지 담긴 ', MUTED), ('문의 내용', INK), ('이 만들어져요', MUTED)], 40, 666, 1.75, 500),
        ([('복사하거나 바로 전화 걸기', INK)], 38, 790, 7.5, 600),
    ])
def FV():
    return PhoneScene('fav', 8.4, 'left', [
        ([('자주 가는 곳은', INK)], 100, 290, 0.45, 700),
        ([('★ ', (232, 163, 0)), ('한 번에', BLUE)], 104, 430, 0.85, 750),
        ([('즐겨찾기한 곳은 홈 맨 위에서 바로 열려요', MUTED)], 40, 610, 1.6, 500),
        ([('휴대폰 홈 화면에 앱처럼 설치도 돼요', MUTED)], 40, 666, 1.75, 500),
    ])

# ---------- 장면: AI 원칙 (문구 갱신) ----------
class S7b(S7):
    def frame(self, t):
        cv = canvas(); out = self.dur - 0.35; fade = 1 - eio(prog(t, out, 0.35))
        rise(cv, [('AI는 ', INK), ('고르기만', BLUE), (', 지어내지 않아요', INK)], 84, W / 2, 210, t, 0.2, 750, anchor='mt', out=out)
        x0, gap, y = 150, 100, 450
        for i, (im, pad) in enumerate(self.boxes):
            st = 0.7 + i * 0.4; p = eo(prog(t, st, 0.45)); x = x0 + i * (340 + gap)
            put(cv, im, x - pad, y - pad + 40 * (1 - p), p * fade)
            if i < 3:
                pa = eio(prog(t, st + 0.25, 0.35))
                if pa > 0:
                    d = ImageDraw.Draw(cv); ax = x + 340 + 18; ay = y + 95; L = (gap - 36) * pa
                    col = MUTED + (int(255 * fade),); d.line((ax, ay, ax + L, ay), fill=col, width=6)
                    if pa > 0.9: d.polygon([(ax + L + 6, ay), (ax + L - 12, ay - 12), (ax + L - 12, ay + 12)], fill=col)
        rise(cv, [('키워드만 ', MUTED), ('20/30', INK), ('  →  키워드 + AI ', MUTED), ('30/30', BLUE), ('   ·   경로가 없는 질문에 지어낸 답 ', MUTED), ('0/10', BLUE)], 40, W / 2, 790, t, 2.6, 500, anchor='mt', out=out)
        return cv

# ---------- 장면: 학우 테스트 결과 ----------
class SR:
    dur = 8.0
    rows = [('휴학 신청', 116, 5), ('계절학기 과목', 47, 13), ('수강 철회', 21, 6)]
    def frame(self, t):
        cv = canvas(); out = self.dur - 0.35; fade = 1 - eio(prog(t, out, 0.35))
        rise(cv, [('단국대 학생 6명이 직접 ', INK), ('찾아봤어요', BLUE)], 76, 150, 120, t, 0.15, 750, out=out)
        rise(cv, [('같은 과제를 학교 사이트로 먼저, 단답으로 나중에 · 로그인한 포털 첫 화면에 없는 정보', MUTED)], 34, 152, 230, t, 0.5, 500, out=out)
        d = ImageDraw.Draw(cv); x0 = 520; scale = 9.0; y = 360
        for i, (name, s, a) in enumerate(self.rows):
            st = 0.9 + i * 0.35; yy = y + i * 190
            rise(cv, [(name, INK)], 48, 150, yy + 22, t, st, 700, out=out)
            ps = eo(prog(t, st + 0.1, 1.1)); pa = eo(prog(t, st + 0.5, 0.6))
            ws = s * scale * ps; wa = a * scale * pa
            al = int(255 * fade)
            d.rounded_rectangle((x0, yy, x0 + max(8, ws), yy + 56), 14, fill=(184, 194, 207, al))
            if ps > 0.05: put(cv, T([(f'{round(s * ps)}초', MUTED)], 38, 600), x0 + ws + 18, yy + 4, fade)
            d.rounded_rectangle((x0, yy + 70, x0 + max(8, wa), yy + 126), 14, fill=BLUE + (al,))
            if pa > 0.05: put(cv, T([(f'{round(a * pa)}초', BLUE)], 38, 700), x0 + wa + 18, yy + 74, fade)
        put(cv, T([('■ ', (184, 194, 207)), ('학교 사이트   ', MUTED), ('■ ', BLUE), ('단답', MUTED)], 32, 500), 150, 960, fade * eo(prog(t, 1.5, 0.5)))
        rise(cv, [('평균 ', MUTED), ('57.8초 → 9.4초', BLUE)], 56, W - 150, 930, t, 2.6, 700, anchor='rt', out=out)
        return cv

# ---------- 장면: 학우 반응 ----------
class SQ:
    dur = 6.6
    Q = ['“최근에 진짜로 휴학 찾는다고 난리 난리였는데, ㄹㅇ 좋다 굿”',
         '“명칭을 몰라도 찾을 수 있어서 좋았어” — 1학년',
         '“나야 3학년이니깐 찾았다 해도, 1학년들한테는 더 좋을 듯”',
         '“이거 진짜 제발 실제로 만들어줘요…학교님…”']
    def frame(self, t):
        cv = canvas(); out = self.dur - 0.35
        rise(cv, [('써 본 학생들의 말', MUTED)], 40, W / 2, 170, t, 0.1, 500, anchor='mt', out=out)
        for i, q in enumerate(self.Q):
            st = 0.4 + i * 0.7
            bub = pill(q, 46, INK, (255, 255, 255), None, 48, 26, 600)
            im, pad = shadowed(bub, 18, 10, 30)
            p = eo(prog(t, st, 0.5)); a = p * (1 - eio(prog(t, out, 0.35)))
            x = W / 2 - im.width / 2 + (-140 if i % 2 == 0 else 140)
            put(cv, im, x, 270 + i * 175 + 30 * (1 - p), a)
        return cv

# ---------- 끝 ----------
class S9b:
    dur = 5.2
    def __init__(self):
        self.u = 1.55; self.p = logo_parts(self.u); self.cx_u = (-181.0 + 238.7) / 2
    def frame(self, t):
        cv = canvas(); u = self.u
        a = eo(prog(t, 0.1, 0.6)); y0 = 260 + 20 * (1 - a)
        X = lambda xu: W / 2 + (xu - self.cx_u) * u
        for n, xo in [('route', -182), ('dot', -182), ('wm', 0)]:
            put(cv, self.p[n], X(xo), y0 + (-15 - 50) * u + 60, a)
        rise(cv, [('신입생도 헤매지 않는 ', INK), ('단국대 포털 길잡이', BLUE)], 60, W / 2, 520, t, 0.5, 700, anchor='mt')
        rise(cv, [('askdan-dku.vercel.app', BLUE)], 52, W / 2, 620, t, 0.8, 700, anchor='mt')
        rise(cv, [('2026 CTL Membership 역량 공모전 「AI로 바꾸는 단국 라이프」', MUTED)], 30, W / 2, 860, t, 1.1, 500, anchor='mt')
        rise(cv, [('만든 사람 ', MUTED), ('D0nghyeon-Kang', INK), ('  ·  단웅이 © 단국대학교', MUTED)], 30, W / 2, 910, t, 1.25, 500, anchor='mt')
        veil(cv, eio(prog(t, self.dur - 0.6, 0.6)), BG)
        return cv

SC = {'s1': S1, 's2': S2b, 's3': S3b, 'g': G, 'rt': RT, 'st': ST, 'fv': FV, 's7': S7b, 'sr': SR, 'sq': SQ, 's9': S9b}
ORD = ['s1', 's2', 's3', 'g', 'rt', 'st', 'fv', 's7', 'sr', 'sq', 's9']
R.SCENES.update(SC)

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'still':
        for t in sys.argv[3:]: R.still(sys.argv[2], t)
    elif cmd == 'scene':
        for n in sys.argv[2:]: R.render_scene(n)
    elif cmd == 'durations':
        d = {n: R.build(n).dur for n in ORD}; print(d, sum(d.values()))
