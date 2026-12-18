#!/usr/bin/env bash
# 게시가 끝난 '경매 결과 해부' 카드뉴스의 제작 파일을 정리한다(사용자 지시 2026-12-18: 게시 후 제작 파일·소스는 남기지 않음).
# 사용법: bash tools/cleanup_card.sh YYYYMMDD [media_id]
# - posts/auction/게시기록.json 에 날짜·사건번호·제목 한 줄을 남긴 뒤(같은 사건 재사용 방지용 — 맥 사건 선정 작업이 posts/auction/*.json 의 case_no 를 읽음)
# - posts/auction/<날짜>.json, cards/R<id>-*.jpg, cards/bg/R<id>*·A<id>-map.jpg, posts/mapjobs/A<id>.json, assets/maps/status/A<id>.txt 를 git rm 한다.
# commit·push는 부르는 쪽이 한다.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
id=$1; mid=${2:-}
[[ "$id" =~ ^[0-9]{8}$ ]] || { echo "잘못된 id: $id"; exit 1; }
d="${id:0:4}-${id:4:2}-${id:6:2}"
f="posts/auction/$d.json"
REC="posts/auction/게시기록.json"
if [ -f "$f" ]; then
  python3 - "$f" "$REC" "$d" "$mid" <<'PY'
import json, os, sys
f, rec, d, mid = sys.argv[1:5]
data = json.load(open(f))
posts = data.get("posts", [data])
r = json.load(open(rec)) if os.path.exists(rec) else {"posts": []}
have = {(p.get("date"), p.get("case_no")) for p in r["posts"]}
for p in posts:
    if (d, p.get("case_no")) in have:
        continue
    r["posts"].append({"type": "posted_record", "id": p.get("id"), "date": d,
        "case_no": p.get("case_no"), "title": p.get("title"),
        "media_id": mid or None, "kind": p.get("type")})
json.dump(r, open(rec, "w"), ensure_ascii=False, indent=1)
open(rec, "a").write("\n")
PY
  git add "$REC"
fi
shopt -s nullglob
files=("$f" cards/R"$id"-*.jpg cards/bg/R"$id"* cards/bg/A"$id"-map.jpg posts/mapjobs/A"$id".json assets/maps/status/A"$id".txt)
shopt -u nullglob
git rm -q --ignore-unmatch -- "${files[@]}"
echo "정리: $id"
