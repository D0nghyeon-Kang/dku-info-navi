"""앱·인트로 HTML을 다시 만든다.
- app/index.html, site/app/index.html ← src/app_template.html + src/kb.py (지식베이스)
- site/api/_kb.js  ← src/kb.py (AI 함수가 고를 수 있는 경로 목록)
- intro/index.html ← src/intro_template.html + data/summary.json
사용: python3 build.py
"""
import json, sys, pathlib
ROOT = pathlib.Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))
from kb import KB, GUIDE, FIRST  # noqa: E402

def embed(obj):
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")

assert len({k["id"] for k in KB}) == len(KB), "지식베이스 id 중복"
_ids = {k["id"] for k in KB}
assert all(r in _ids for g in GUIDE for r in g["routes"]) and all(r in _ids for r in FIRST), "가이드에 없는 경로 id"
(ROOT / "data" / "kb.json").write_text(json.dumps(KB, ensure_ascii=False, indent=1), encoding="utf-8")
app = (ROOT / "src" / "app_template.html").read_text(encoding="utf-8").replace("__KB__", embed(KB)).replace("__GUIDE__", embed(GUIDE)).replace("__FIRST__", embed(FIRST))
(ROOT / "app" / "index.html").write_text(app, encoding="utf-8")
(ROOT / "site" / "app" / "index.html").write_text(app, encoding="utf-8")
for _f in ["danwoong.png", "manifest.webmanifest", "sw.js", "icons/icon-192.png", "icons/icon-512.png", "icons/maskable-512.png", "icons/apple-touch-icon.png"]:
    (ROOT / "site" / "app" / _f).parent.mkdir(parents=True, exist_ok=True)
    (ROOT / "site" / "app" / _f).write_bytes((ROOT / "app" / _f).read_bytes())
(ROOT / "site" / "api" / "_kb.js").write_text(
    "// build.py 가 만든 파일이에요. 직접 고치지 말고 src/kb.py 를 고친 뒤 build.py 를 실행하세요.\nexport const KB = "
    + json.dumps([{k: e[k] for k in ("id", "t", "kw", "ok", "path", "note", "contact", "url", "src")} for e in KB], ensure_ascii=False) + ";\n", encoding="utf-8")
summary = json.loads((ROOT / "data" / "summary.json").read_text(encoding="utf-8"))
intro = (ROOT / "src" / "intro_template.html").read_text(encoding="utf-8").replace("__DATA__", embed(summary))
(ROOT / "intro" / "index.html").write_text(intro, encoding="utf-8")
print(f"app: {len(KB)}개 경로 · intro: 게시글 {summary['total']}건")
