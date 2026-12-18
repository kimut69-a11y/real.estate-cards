#!/usr/bin/env bash
# 게시가 끝난 판례 쇼츠의 제작 파일을 정리한다(사용자 지시 2026-12-18: 게시 후 제작 파일·소스는 남기지 않음).
# 사용법: bash tools/cleanup_short.sh YYYYMMDD [YYYYMMDD ...]
# - posts/shorts_log.md 에 날짜·제목·판결 한 줄을 남긴 뒤(같은 판결 재사용 방지용, 이미 있으면 건너뜀)
# - posts/daily/<날짜>.json, reels/S<id>*.mp4·jpg, assets/photos/{auto,cand,status}/S<id>* 를 git rm 한다.
# - assets/photos/used.json(같은 사진 재사용 방지)과 LICENSES.md(사진 출처)는 남긴다.
# commit·push는 부르는 쪽이 한다.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
LOG=posts/shorts_log.md
[ -f "$LOG" ] || printf '# 게시한 판례 쇼츠 기록\n\n게시 후 제작 파일은 지우고 이 표만 남깁니다(같은 판결을 다시 쓰지 않기 위한 기록). 원본이 필요하면 git 기록에서 꺼낼 수 있습니다.\n\n| 날짜 | 제목 | 판결·출처 |\n|---|---|---|\n' > "$LOG"
for id in "$@"; do
  [[ "$id" =~ ^[0-9]{8}$ ]] || { echo "잘못된 id: $id"; exit 1; }
  d="${id:0:4}-${id:4:2}-${id:6:2}"
  f="posts/daily/$d.json"
  if [ -f "$f" ]; then
    python3 - "$f" "$LOG" "$d" <<'PY'
import json, sys
f, log, d = sys.argv[1:4]
data = json.load(open(f))
posts = data.get("posts", [data]) if isinstance(data, dict) else data
text = open(log, encoding="utf-8").read()
with open(log, "a", encoding="utf-8") as out:
    for p in posts:
        if p.get("type") != "short" or p.get("kind") == "auction_result":
            continue
        title = (p.get("title") or "").replace("|", "/")
        src = (p.get("src") or "").replace("|", "/").replace("\n", " ")
        if f"| {d} | {title} |" in text:
            continue
        out.write(f"| {d} | {title} | {src} |\n")
PY
  fi
  shopt -s nullglob
  files=("$f" reels/S"$id"*.mp4 reels/S"$id"*.jpg assets/photos/auto/S"$id"* assets/photos/cand/S"$id"* assets/photos/status/S"$id"*)
  shopt -u nullglob
  git rm -q --ignore-unmatch -- "${files[@]}"
  git add "$LOG"
  echo "정리: $id"
done
