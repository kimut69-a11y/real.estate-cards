#!/usr/bin/env bash
# 지도 작업 파일 posts/mapjobs/A<id>.json 을 push한 뒤, GitHub Actions(auction-map)가 지도를 만들어 올릴 때까지 기다린다.
# 사용법: bash tools/wait_map.sh YYYYMMDD [최대초=300]
# assets/maps/status/A<id>.txt 가 생기면 내용을 출력(OK 또는 MAP 실패). 시간 초과면 TIMEOUT.
id=$1; max=${2:-300}; t=0
cd "$(dirname "$0")/.."
while [ $t -lt $max ]; do
  git pull -q --rebase origin main >/dev/null 2>&1
  if [ -f "assets/maps/status/A$id.txt" ]; then cat "assets/maps/status/A$id.txt"; exit 0; fi
  sleep 15; t=$((t+15))
done
echo "TIMEOUT: 지도 자동 생성 결과가 ${max}초 안에 오지 않음"
