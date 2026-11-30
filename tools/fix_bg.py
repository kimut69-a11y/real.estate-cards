#!/usr/bin/env python3
"""경매 표지 사진(base64) 받기 + 전송 중 깨진 글자 자동 복구.

사용법: python3 tools/fix_bg.py <sha256> <출력.jpg> [base64파일]
- base64파일을 주지 않으면 이 세션 기록(~/.claude/projects/**/*.jsonl)에서
  "<<<BG sha256=<해시>" 블록을 찾아 원문 그대로 꺼낸다(손으로 옮겨 적지 않으므로 오타가 없음).
- 디코드 결과의 sha256이 맞으면 그대로 저장.
- 안 맞으면 전송 중 빠진/더 붙은 글자를 찾는다:
  JPEG 허프만 스트림을 실제로 풀어 깨진 위치를 좁힌 뒤, 그 앞 구간에서
  1~2글자 삭제 / 1~2글자 삽입 / 1글자 치환을 시도해 sha256이 정확히 같아지는 것만 채택.
  (해시가 일치해야만 저장하므로 원본과 다른 사진이 들어갈 일은 없음)
출력: 첫 줄 "OK 그대로" / "OK 복구(<내용>)" / "FAIL <이유>". 종료코드 0=OK, 1=FAIL.
"""
import base64, glob, hashlib, os, re, struct, sys, time

A = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
LIMIT = float(os.environ.get('FIX_BG_LIMIT', '420'))  # 복구 시도 최대 초


def find_payload(h):
    pat = re.compile(r'<<<BG sha256=' + h + r'\s*(?:\\n|\s)+\s*([A-Za-z0-9+/=]{100,})')
    files = sorted(glob.glob(os.path.expanduser('~/.claude/projects/**/*.jsonl'), recursive=True),
                   key=os.path.getmtime, reverse=True)
    for f in files:
        try:
            m = pat.search(open(f, encoding='utf-8', errors='ignore').read())
        except OSError:
            continue
        if m:
            return m.group(1)
    return None


def b64(s):
    s = s.rstrip('=')
    s = s[:len(s) // 4 * 4 + (len(s) % 4 if len(s) % 4 != 1 else 0)]
    return base64.b64decode(s + '=' * (-len(s) % 4))


# ---- 최소 baseline JPEG 허프만 디코더: 스트림이 깨지는 바이트 위치를 돌려줌 ----
def jpeg_fail(D):
    try:
        i = 2; dht = {}; comps = []; W = H = 0
        while True:
            if D[i] != 0xff:
                return i
            m = D[i + 1]; L = struct.unpack('>H', D[i + 2:i + 4])[0]; seg = D[i + 4:i + 2 + L]
            if m in (0xc0, 0xc1):
                H, W = struct.unpack('>HH', seg[1:5]); n = seg[5]
                comps = [(seg[6 + 3 * k], seg[7 + 3 * k] >> 4, seg[7 + 3 * k] & 15) for k in range(n)]
            elif m == 0xc2:
                return None  # progressive: 위치 추정 불가
            elif m == 0xc4:
                j = 0
                while j < len(seg):
                    tc = seg[j]; cnt = seg[j + 1:j + 17]; vals = seg[j + 17:j + 17 + sum(cnt)]
                    code = 0; k = 0; tab = {}
                    for l in range(16):
                        for _ in range(cnt[l]):
                            tab[(l + 1, code)] = vals[k]; k += 1; code += 1
                        code <<= 1
                    dht[tc] = tab; j += 17 + sum(cnt)
            elif m == 0xda:
                ns = seg[0]; sel = {seg[1 + 2 * k]: (seg[2 + 2 * k] >> 4, seg[2 + 2 * k] & 15) for k in range(ns)}
                s = i + 2 + L; break
            i += 2 + L
    except Exception:
        return 0
    hm = max(c[1] for c in comps); vm = max(c[2] for c in comps)
    mcus = (-(-W // (8 * hm))) * (-(-H // (8 * vm)))
    st = {'pos': s, 'buf': 0, 'nb': 0}

    def bit():
        if st['nb'] == 0:
            c = D[st['pos']]; st['pos'] += 1
            if c == 0xff:
                if D[st['pos']] == 0:
                    st['pos'] += 1
                else:
                    raise ValueError
            st['buf'] = c; st['nb'] = 8
        st['nb'] -= 1
        return (st['buf'] >> st['nb']) & 1

    def huff(tab):
        code = 0
        for l in range(1, 17):
            code = (code << 1) | bit()
            v = tab.get((l, code))
            if v is not None:
                return v
        raise ValueError

    try:
        for _ in range(mcus):
            for cid, h, v in comps:
                td, ta = sel[cid]
                for _ in range(h * v):
                    t = huff(dht[td])
                    for _ in range(t): bit()
                    k = 1
                    while k < 64:
                        rs = huff(dht[16 + ta]); r, sz = rs >> 4, rs & 15
                        if sz == 0:
                            if r == 15:
                                k += 16; continue
                            break
                        k += r
                        if k > 63:
                            raise ValueError
                        for _ in range(sz): bit()
                        k += 1
        return None
    except Exception:
        return st['pos']


def repair(b, H):
    t0 = time.time()
    D = b64(b[:len(b) // 4 * 4])
    f = jpeg_fail(D)
    hi = len(b) if f is None else min(len(b), f * 4 // 3 + 16)
    lo = max(0, hi - 8000)
    r = len(b) % 4
    ops = {2: ['ins2', 'del2'], 3: ['ins1', 'del3x'], 1: ['del1', 'ins3x'], 0: ['sub1', 'del2ins2x']}[r]
    TAIL = {}

    def tail(k):
        if k not in TAIL:
            TAIL[k] = base64.b64decode(b[k:]) if (len(b) - k) % 4 == 0 else None
        return TAIL[k]

    def check(s):
        try:
            return hashlib.sha256(b64(s)).digest() == H
        except Exception:
            return False

    # 1) 삭제(빠르다) — 끝에서 앞으로
    for op in ops:
        if op == 'del1':
            for p in range(hi, lo - 1, -1):
                s = b[:p] + b[p + 1:]
                if check(s): return s, f'{p}번째 글자 삭제'
        if op == 'del2':
            for p in range(hi, lo - 1, -1):
                s = b[:p] + b[p + 2:]
                if check(s): return s, f'{p}번째 2글자 삭제'
    # 2) 삽입/치환 — 앞부분 해시를 재사용해 빠르게
    for op in ops:
        if op not in ('ins1', 'ins2', 'sub1'):
            continue
        n = {'ins1': 1, 'ins2': 2, 'sub1': 1}[op]
        combos = [''.join(c) for c in __import__('itertools').product(A, repeat=n)]
        for g in range(hi // 4 * 4, lo // 4 * 4 - 4, -4):  # 깨진 지점 바로 앞부터 거꾸로
            if time.time() - t0 > LIMIT:
                return None, '시간 초과'
            base = hashlib.sha256(base64.b64decode(b[:g]))
            for off in range(4):
                p = g + off
                for c in combos:
                    if op == 'sub1':
                        s8 = b[g:p] + c + b[p + 1:g + 8]; nxt = g + 8
                    else:
                        s8 = (b[g:p] + c + b[p:])[:8]; nxt = g + 8 - n
                    tl = tail(nxt)
                    if tl is None or len(s8) < 8:
                        continue
                    hh = base.copy(); hh.update(base64.b64decode(s8)); hh.update(tl)
                    if hh.digest() == H:
                        s = b[:p] + c + (b[p + 1:] if op == 'sub1' else b[p:])
                        return s, f'{p}번째 위치 {"치환" if op == "sub1" else "삽입"} {c!r}'
    return None, '복구 후보 없음'


def main():
    h, out = sys.argv[1].lower(), sys.argv[2]
    b = open(sys.argv[3]).read().strip().replace('\n', '').replace(' ', '') if len(sys.argv) > 3 else find_payload(h)
    if not b:
        print('FAIL BG 블록을 찾지 못함'); sys.exit(1)
    H = bytes.fromhex(h)
    try:
        raw = b64(b)
        if hashlib.sha256(raw).digest() == H:
            open(out, 'wb').write(raw); print('OK 그대로'); return
    except Exception:
        pass
    s, why = repair(b, H)
    if s is None:
        print('FAIL ' + why); sys.exit(1)
    open(out, 'wb').write(b64(s)); print(f'OK 복구({why})')


if __name__ == '__main__':
    main()
