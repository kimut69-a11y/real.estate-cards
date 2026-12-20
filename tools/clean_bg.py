#!/usr/bin/env python3
"""표지 사진 해시가 안 맞을 때(전송 중 깨짐) 깨진 그대로 디코드해 색 얼룩(파란·보라 점)을 지워 저장.

사용법: python3 tools/clean_bg.py <sha256> <출력.jpg> [base64파일]
- fix_bg.py 가 FAIL 한 뒤에만 쓴다. base64파일이 없으면 세션 기록에서 <<<BG sha256=<해시> 블록을 찾는다.
- 출력: "OK 정리(<가로>x<세로>, 얼룩 <비율>%)" / "FAIL <이유>". 종료코드 0=OK, 1=FAIL.
- 얼룩이 사진의 35%를 넘으면 너무 많이 깨진 것으로 보고 FAIL(사진 없이 진행).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import io
import numpy as np
from PIL import Image, ImageFilter
import fix_bg


def main():
    if len(sys.argv) < 3:
        print('FAIL 사용법: clean_bg.py <sha256> <출력.jpg> [base64파일]'); return 1
    h, out = sys.argv[1], sys.argv[2]
    p = open(sys.argv[3]).read().strip() if len(sys.argv) > 3 else fix_bg.find_payload(h)
    if not p:
        print('FAIL BG 블록 없음'); return 1
    try:
        im = Image.open(io.BytesIO(fix_bg.b64(p))); im.load()
        im = im.convert('YCbCr')
    except Exception as e:
        print('FAIL 디코드 불가', e); return 1
    a = np.array(im).astype(int)
    med = np.array(im.filter(ImageFilter.MedianFilter(15))).astype(int)
    d = np.abs(a[..., 1] - med[..., 1]) + np.abs(a[..., 2] - med[..., 2])
    mask = Image.fromarray(((d > 18) * 255).astype('uint8')).filter(ImageFilter.MaxFilter(5))
    mask = np.array(mask) > 0
    ratio = mask.mean()
    if ratio > 0.35:
        print(f'FAIL 얼룩이 너무 많음 {ratio*100:.0f}%'); return 1
    ym = np.array(im.filter(ImageFilter.MedianFilter(5))).astype(int)
    b = a.copy()
    b[mask, 1:] = med[mask, 1:]
    b[mask, 0] = ym[mask, 0]
    Image.fromarray(b.astype('uint8'), 'YCbCr').convert('RGB').save(out, quality=92)
    print(f'OK 정리({im.size[0]}x{im.size[1]}, 얼룩 {ratio*100:.0f}%)'); return 0


if __name__ == '__main__':
    sys.exit(main())
