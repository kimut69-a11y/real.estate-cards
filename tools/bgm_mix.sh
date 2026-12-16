#!/usr/bin/env bash
# 영상에 BGM 섞기 (나레이션 우선: BGM은 낮게 깔고 말할 때 자동으로 더 줄임, 전체 -14 LUFS)
# 사용법: bash tools/bgm_mix.sh <영상.mp4> <BGM.wav|mp3> <출력.mp4>
# BGM이 영상보다 짧으면 4초 겹쳐 이어 붙여 반복, 시작 1.5초 페이드인·끝 4초 페이드아웃
# 음원 파일은 공개 저장소에 넣지 않는다(맥 '01_경매/유튜브/BGM' 폴더에서 가져옴). 출처는 설명란에: 🎵 BGM: SlowSnails @SlowSnails
set -e
V="$1"; B="$2"; O="$3"; T=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V")
TMP=$(mktemp -d); BD=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$B")
N=$(python3 -c "import math;print(max(1,math.ceil(($T+4)/($BD-4))))")
cp "$B" "$TMP/loop.wav"
for i in $(seq 2 $N); do ffmpeg -v error -y -i "$TMP/loop.wav" -i "$B" -filter_complex "[0][1]acrossfade=d=4:c1=tri:c2=tri" "$TMP/l2.wav"; mv "$TMP/l2.wav" "$TMP/loop.wav"; done
FO=$(python3 -c "print(max(0,$T-4))")
ffmpeg -v error -y -i "$TMP/loop.wav" -af "atrim=0:$T,asetpts=N/SR/TB,afade=t=in:d=1.5,afade=t=out:st=$FO:d=4,loudnorm=I=-30:TP=-6:LRA=7" -ar 44100 -ac 2 "$TMP/bgm.wav"
ffmpeg -v error -y -i "$V" -i "$TMP/bgm.wav" -filter_complex "[0:a]asplit=2[v][sc];[1:a][sc]sidechaincompress=threshold=0.02:ratio=6:attack=40:release=600:makeup=1[bd];[v][bd]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95,loudnorm=I=-14:TP=-1.5:LRA=11[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -ar 48000 -movflags +faststart "$O"
rm -rf "$TMP"; echo "OK $O"
