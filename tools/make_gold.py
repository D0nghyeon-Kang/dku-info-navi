"""에타 질문 112건 정답 경로 초안(data/gold.json)을 만든다.
초안은 AI가 붙였고, 사람이 data/gold.json 을 직접 검토해 reviewed_by_human 을 true 로 바꾼다.
사용: python3 tools/make_gold.py   (이미 검토한 gold.json 이 있으면 덮어쓰지 않는다)
"""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'data' / 'private' / 'gold.json'
if OUT.exists() and json.loads(OUT.read_text(encoding='utf-8')).get('reviewed_by_human'):
    sys.exit('gold.json 은 이미 사람이 검토했어요. 덮어쓰지 않아요.')

G = {0: ['volunteer'], 1: ['curriculum'], 2: ['extracurricular'], 3: ['grad-eng'], 4: ['shuttle-c'], 5: ['seasonal', 'timetable'],
     6: ['lost'], 7: ['lost'], 8: ['register', 'calendar'], 9: ['shuttle-c'], 10: ['seasonal'], 11: [], 12: ['shuttle-j', 'shuttle-c'],
     13: ['ecampus', 'grades'], 14: ['grad-result'], 15: [], 16: ['seasonal', 'calendar'], 17: ['ecampus'], 18: ['grad-eng'],
     19: ['facility'], 20: ['seasonal'], 21: ['scholarship'], 22: ['grad-eng'], 23: ['double-major'], 24: [], 25: ['volunteer'],
     26: ['grad-eng'], 27: ['grad-sim', 'curriculum'], 28: ['credit-limit'], 29: ['volunteer'], 30: ['grad-eng'], 31: [], 32: [],
     33: ['toeic'], 34: ['email'], 35: ['ecampus', 'timetable'], 36: ['facility', 'library'], 37: [], 38: ['ecampus', 'timetable'],
     39: ['toeic'], 40: ['facility'], 41: ['grad-result', 'grad-sim'], 42: ['extracurricular'], 43: ['thesis'], 44: ['ecampus'],
     45: [], 46: ['double-major'], 47: ['ecampus', 'timetable'], 48: ['grad-eng'], 49: ['extracurricular'], 50: ['email'],
     51: ['cafeteria'], 52: [], 53: ['volunteer'], 54: ['ecampus'], 55: ['ecampus', 'timetable'], 56: ['ecampus', 'timetable'],
     57: ['grad-sim', 'curriculum'], 58: ['seasonal', 'calendar'], 59: ['grad-eng'], 60: ['grades'], 61: ['credit-limit', 'grad-sim'],
     62: ['career'], 63: ['shuttle-c', 'shuttle-j'], 64: ['ecampus', 'timetable'], 65: ['curriculum'], 66: ['extracurricular', 'certificate'],
     67: ['email'], 68: ['career'], 69: ['prof'], 70: ['prof'], 71: ['double-major'], 72: ['clubs'], 73: ['ecampus'], 74: ['leave'],
     75: ['calendar'], 76: ['seasonal'], 77: ['seasonal'], 78: ['career', 'extracurricular'], 79: ['extracurricular', 'career'],
     80: ['clubs'], 81: ['extracurricular', 'career'], 82: ['ecampus'], 83: ['extracurricular'], 84: ['career'], 85: ['absence'],
     86: ['extracurricular', 'ecampus'], 87: [], 88: ['library'], 89: ['extracurricular'], 90: [], 91: ['scholarship'], 92: ['timetable'],
     93: ['lost'], 94: ['dorm'], 95: ['shuttle-j', 'shuttle-c'], 96: ['facility'], 97: ['prof'], 98: [], 99: ['career', 'extracurricular'],
     100: [], 101: ['ecampus'], 102: [], 103: ['drop-add'], 104: ['drop-add'], 105: ['certificate'], 106: [], 107: ['double-major', 'calendar'],
     108: ['grades'], 109: ['grades'], 110: ['drop-add', 'register'], 111: ['seasonal']}
NOTE = {11: '교내대회 총장상 혜택 — 맞는 경로 없음', 15: '추가학기 학점 규정 질문 — 맞는 경로 없음', 24: '수상이력 조회 — 경로 없음',
        31: '헌혈차 일정 — 경로 없음', 32: '학과별 JLPT 제출 일정 — 학과 공지라 경로 없음', 36: '24시 강의실 — 시설·열람실 중 하나면 인정',
        37: '학과 학술제 장소 — 경로 없음', 45: '빨간버스(광역버스) 예약 — 학교 경로 아님', 52: '총학 공약 — 경로 없음',
        87: '근로 출근부 앱 — 경로 없음', 90: '근로장학 구하기 — 경로 없음', 98: '교재 구매 — 경로 없음',
        100: '귀향버스 — 총학 운영, 경로 없음', 102: 'HUSS/COSS 신청 — 확실한 경로 없음', 106: '첨단산업융합학부 수업 장소 — 경로 없음'}

posts = json.loads((ROOT / 'data' / 'private' / 'summary.json').read_text(encoding='utf-8'))['posts']
assert len(posts) == len(G) == 112
items = [{'i': i, 'q': f"{p['title']} / {p['body'][:40]}", 'ids': G[i], **({'note': NOTE[i]} if i in NOTE else {})} for i, p in enumerate(posts)]
OUT.write_text(json.dumps({
    'about': '에타 질문 112건의 정답 경로 id. ids 중 하나가 1등이면 정답. 빈 배열은 지식베이스에 맞는 경로가 없는 질문.',
    'reviewed_by_human': False, 'items': items}, ensure_ascii=False, indent=1), encoding='utf-8')
print(f"정답 있음 {sum(1 for v in G.values() if v)}건 · 경로 없음 {sum(1 for v in G.values() if not v)}건")
