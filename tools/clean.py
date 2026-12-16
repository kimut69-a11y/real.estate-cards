#!/usr/bin/env python3
"""경매해부학 '클린' 스타일 숏폼 제작기 (2026-12-16 브랜드 개편: 남색 배경 · 숫자는 로고처럼 사선 절개 · 핵심 장면 전환에 노란 칼선 스윕 · 끝 카드 '해' 로고) (9:16, 1080x1920, AI 나레이션) — 2026-12-16 시안.

shorts.py(빠른 1분 썰, 낙서·스티커·효과음)와 다른, 차분한 해설 영상 스타일:
- 느린 호흡: 합성 1.0배속·재생 1.0배, 문장 사이 0.35초 쉼 (60~90초)
- 어두운 단색 배경 + 둥근 모서리 사진 카드 / 숫자 카드 / 막대 비교 / 챕터 제목
- 장면 사이 부드러운 디졸브(0.35초), 천천히 확대(Ken Burns), 스티커·효과음 없음
- 상단 얇은 진행 막대, 하단 깔끔한 자막(강조어 라임색)

사용법: python3 tools/clean.py <posts json> [id ...]   (type=short 이고 "style": "clean" 인 게시물, id 지정 시 그 id만)
대본 형식은 shorts.py와 같고, 장면 종류는 아래(shorts.py 장면도 자동으로 비슷한 클린 장면으로 바뀜):
  photo   {"photo": "auto/S..-3", "label": "거제 코아루파크드림", "tag": "📍"}
  stat    {"label": "실제 낙찰가", "value": "1억 4,600만", "note": "감정가의 66%", "accent": "#C6F432"}
  compare {"rows": [["경매해부학 예상 상한", "1억 3,333만", 91], ["실제 낙찰가", "1억 4,600만", 100, true]]}  (4번째 true = 강조)
  chapter {"kicker": "Q.", "text": "이 가격이면<br>얼마 남을까?"}
  icon    {"emoji": "🏫", "text": "지세포중 약 240m", "sub": "단지 기준 직선거리"}
  list    {"title": "비용 (추정)", "items": [["취득세", "약 160만"], ...], "total": ["합계", "약 1,000만"]}
  end     {"text": "...", "sub": "팔로우"}
"""
import json, os, sys, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shorts as S  # noqa: E402
from emoji import emoji_html  # noqa: E402

ROOT, W, H, FPS = S.ROOT, S.W, S.H, S.FPS
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brand
BG, CARD, MUTED, TXT, ACC = brand.INK, "#151B2B", "#8E9AB8", "#F5F7FA", brand.YELLOW
XF = 0.35     # 디졸브 길이
GAP = 0.25    # 문장 사이 쉼

CSS = """<style>
@font-face{font-family:'NSK';src:url('file://%(r)s/fonts/NotoSansKR[wght].ttf');font-weight:100 900}
@font-face{font-family:'EMJ';src:url('file://%(r)s/fonts/NotoColorEmoji.ttf')}
html,body{margin:0;background:transparent}
*{box-sizing:border-box}
.cv{width:1080px;height:1920px;position:relative;overflow:hidden;font-family:'NSK','EMJ',sans-serif;word-break:keep-all;color:%(t)s;letter-spacing:-1.5px}
.bg{position:absolute;inset:0;background:radial-gradient(ellipse 95%% 58%% at 50%% 40%%,#1E2F63 0%%,#121A33 45%%,%(bg)s 78%%)}
.cut{position:relative;display:inline-block;line-height:1.05}
.cut .a,.cut .b{position:absolute;inset:0}
.cut .a{clip-path:polygon(0 0,100%% 0,100%% 34%%,0 66%%)}
.cut .b{clip-path:polygon(0 66%%,100%% 34%%,100%% 100%%,0 100%%);transform:translate(8px,6px);color:%(a)s}
.stage{position:absolute;left:70px;right:70px;top:300px;height:1000px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:34px;text-align:center}
.mut{color:%(m)s}
.sub{position:absolute;left:80px;right:80px;top:1400px;text-align:center;font-weight:700;font-size:58px;line-height:1.42;color:#fff;text-shadow:0 4px 18px rgba(0,0,0,.6)}
.sub b{color:%(a)s;font-weight:800}
</style>""" % {"r": ROOT, "bg": BG, "m": MUTED, "t": TXT, "a": ACC}


def cut(text):
    """경매해부학 로고처럼 사선으로 잘린 글자(위 흰색 / 아래 노란색이 살짝 어긋남)."""
    return (f'<span class="cut"><span style="visibility:hidden">{text}</span>'
            f'<span class="a">{text}</span><span class="b">{text}</span></span>')


SLASH_N = 11  # 사선 스윕 프레임 수(30fps ≈ 0.37초)


def slash_frames():
    """핵심 장면(숫자·챕터)으로 바뀔 때 화면을 가로지르는 노란 사선 — '해부' 칼선. 한 번 만들어 캐시."""
    d = "/tmp/haebu_slash"
    if os.path.exists(f"{d}/s{SLASH_N-1:02d}.png"):
        return d
    os.makedirs(d, exist_ok=True)
    from PIL import Image, ImageDraw, ImageFilter
    import math
    ang = math.radians(-22)
    L = 2600
    for i in range(SLASH_N):
        t = i / (SLASH_N - 1)
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        cx, cy = -200 + (W + 400) * min(1, t * 1.25), H * 0.5 + 300 - 600 * min(1, t * 1.25)
        dx, dy = math.cos(ang) * L / 2, math.sin(ang) * L / 2
        a = int(255 * (1 - max(0, (t - 0.55) / 0.45)))
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(glow).line([(cx - dx, cy - dy), (cx + dx, cy + dy)], fill=(255, 200, 61, int(a * .55)), width=46)
        glow = glow.filter(ImageFilter.GaussianBlur(22))
        dr.line([(cx - dx, cy - dy), (cx + dx, cy + dy)], fill=(255, 200, 61, a), width=12)
        Image.alpha_composite(glow, im).save(f"{d}/s{i:02d}.png")
    return d


def to_clean(sc):
    """shorts.py 장면을 클린 장면으로 바꿈."""
    t = sc.get("type")
    if t in ("photo", "stat", "compare", "chapter", "icon", "list", "end"):
        if t == "compare" and "a" in sc:
            return {"type": "compare", "rows": [sc["a"][:3], list(sc["b"][:3]) + [True]]}
        return sc
    if t == "money":
        return {"type": "stat", "label": sc.get("label", ""), "value": sc.get("amount", ""), "emoji": sc.get("emoji")}
    if t in ("title", "court"):
        return {"type": "chapter", "text": sc.get("text", "")}
    if t == "char":
        return {"type": "chapter", "kicker": sc.get("label", ""), "text": "“" + sc.get("say", "") + "”"}
    return {"type": "icon", "emoji": sc.get("emoji", "📌"), "text": sc.get("text") or sc.get("label") or ""}


def scene_html(sc, seed=0):
    sc = to_clean(sc); t = sc["type"]
    if t == "photo":
        f = S.find_photo(sc.get("photo", ""), seed)
        lab = (f'<div style="position:absolute;left:0;right:0;top:1150px;text-align:center"><span style="display:inline-block;background:rgba(255,255,255,.08);'
               f'border:2px solid rgba(255,255,255,.14);border-radius:999px;padding:14px 34px;font-size:46px;font-weight:700">{sc.get("tag","")} {sc["label"]}</span></div>') if sc.get("label") else ""
        img = (f'<div style="position:absolute;left:60px;right:60px;top:330px;height:780px;border-radius:36px;overflow:hidden;box-shadow:0 30px 80px rgba(0,0,0,.55);'
               f'background:url(\'file://{f}\') {sc.get("pos","center")}/cover no-repeat"></div>') if f else ""
        back = (f'<div style="position:absolute;inset:-60px;background:url(\'file://{f}\') center/cover;filter:blur(60px) brightness(.28) saturate(1.2)"></div>') if f else ""
        return f'<div class="cv"><div class="bg"></div>{back}{img}{lab}</div>'
    if t == "stat":
        em = f'<div>{emoji_html(sc["emoji"], 150)}</div>' if sc.get("emoji") else ""
        note = f'<div class="mut" style="font-size:46px;font-weight:600">{sc["note"]}</div>' if sc.get("note") else ""
        body = (f'{em}<div class="mut" style="font-size:54px;font-weight:700">{sc["label"]}</div>'
                f'<div style="font-size:{sc.get("size",150)}px;font-weight:900;color:{TXT}">{cut(sc["value"])}</div>'
                f'<div style="width:140px;height:10px;border-radius:6px;background:{ACC}"></div>{note}')
    elif t == "compare":
        rows = ""
        for r in sc["rows"]:
            hi = len(r) > 3 and r[3]
            rows += (f'<div style="width:100%;text-align:left;display:flex;flex-direction:column;gap:16px">'
                     f'<div style="display:flex;justify-content:space-between;font-size:48px;font-weight:700"><span class="mut">{r[0]}</span>'
                     f'<span style="color:{ACC if hi else TXT};font-weight:900">{r[1]}</span></div>'
                     f'<div style="height:46px;border-radius:23px;background:rgba(255,255,255,.07)"><div style="width:{max(4,min(100,r[2]))}%;height:100%;border-radius:23px;'
                     f'background:{ACC if hi else "#5B6475"}"></div></div></div>')
        title = f'<div style="font-size:56px;font-weight:800;align-self:flex-start">{sc["title"]}</div>' if sc.get("title") else ""
        body = f'{title}<div style="width:100%;display:flex;flex-direction:column;gap:64px">{rows}</div>'
    elif t == "chapter":
        k = (f'<div style="font-size:46px;font-weight:900;color:{BG};background:{ACC};border-radius:999px;padding:10px 34px">{sc["kicker"]}</div>'
             if sc.get("kicker") else "")
        body = (f'{k}<div style="font-size:{sc.get("size",104)}px;font-weight:900;line-height:1.25">{sc["text"]}</div>'
                f'<div style="width:420px;height:10px;border-radius:5px;background:{ACC};transform:rotate(-8deg);box-shadow:0 0 24px rgba(255,200,61,.5)"></div>')
    elif t == "icon":
        s2 = f'<div class="mut" style="font-size:46px;font-weight:600">{sc["sub"]}</div>' if sc.get("sub") else ""
        body = (f'<div style="width:300px;height:300px;border-radius:50%;background:{CARD};border:2px solid rgba(255,255,255,.08);display:flex;align-items:center;justify-content:center">'
                f'{emoji_html(sc["emoji"], 170)}</div><div style="font-size:{sc.get("size",80)}px;font-weight:900;line-height:1.25">{sc["text"]}</div>{s2}')
    elif t == "list":
        items = "".join(f'<div style="display:flex;justify-content:space-between;font-size:52px;font-weight:700;padding:26px 0;border-bottom:2px solid rgba(255,255,255,.08)">'
                        f'<span class="mut">{a}</span><span>{b}</span></div>' for a, b in sc["items"])
        tot = (f'<div style="display:flex;justify-content:space-between;font-size:62px;font-weight:900;padding-top:30px"><span>{sc["total"][0]}</span>'
               f'<span style="color:{ACC}">{sc["total"][1]}</span></div>') if sc.get("total") else ""
        body = (f'<div style="width:100%;background:{CARD};border-radius:36px;padding:50px 56px;text-align:left;border:2px solid rgba(255,255,255,.06)">'
                f'<div style="font-size:50px;font-weight:800;margin-bottom:14px">{sc.get("title","")}</div>{items}{tot}</div>')
    elif t == "end":
        body = (f'{brand.mono(220)}<div style="font-size:{sc.get("size",92)}px;font-weight:900;line-height:1.28">{sc["text"]}</div>'
                f'<div style="margin-top:10px;background:{ACC};color:{BG};border-radius:999px;padding:26px 56px;font-size:50px;font-weight:900">{sc.get("sub","팔로우")}</div>'
                f'<div class="mut" style="font-size:42px;font-weight:700">{brand.HANDLE} · 유튜브 {brand.NAME}</div>')
    else:
        raise ValueError(t)
    return f'<div class="cv"><div class="bg"></div><div class="stage">{body}</div></div>'


def cover_html(p):
    """릴스 커버(1080x1920): 남색 + 사진 + 사선 절개 큰 숫자 + '해' 로고. p["cover"] = {big, line, kicker, photo}"""
    c = p.get("cover") or {}
    f = S.find_photo(c.get("photo", ""), 0) if c.get("photo") else None
    if not f:
        for ln in p["lines"]:
            for sc in (ln["scene"] if isinstance(ln["scene"], list) else [ln["scene"]]):
                if sc.get("type") == "photo" and sc.get("photo") and not f:
                    f = S.find_photo(sc["photo"], 0)
    ph = (f'<div style="position:absolute;inset:0;background:url(\'file://{f}\') center/cover;filter:brightness(.42) saturate(.9)"></div>') if f else ""
    big = c.get("big", "")
    return (f'<div class="cv"><div class="bg"></div>{ph}'
            f'<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(11,15,26,.35) 0%,rgba(11,15,26,.15) 35%,rgba(11,15,26,.92) 70%,{BG} 100%)"></div>'
            f'<div style="position:absolute;left:70px;top:150px;display:flex;align-items:center;gap:20px;font-size:50px;font-weight:900">{brand.mono(66)}{brand.NAME}</div>'
            f'<div id="box" style="position:absolute;left:70px;right:70px;top:700px;bottom:170px;padding-bottom:24px;display:flex;flex-direction:column;justify-content:flex-end;gap:34px">'
            f'<div><span style="background:{ACC};color:{BG};font-size:50px;font-weight:900;border-radius:999px;padding:12px 36px">{c.get("kicker","1분 경매 판례")}</span></div>'
            f'<div id="t" style="font-size:{c.get("size",230)}px;font-weight:900;letter-spacing:-8px;white-space:nowrap">{cut(big)}</div>'
            f'<div id="q" style="font-size:86px;font-weight:900;line-height:1.22;letter-spacing:-3px">{c.get("line", p.get("title",""))}</div>'
            f'<div style="width:300px;height:10px;border-radius:5px;background:{ACC};transform:rotate(-8deg);box-shadow:0 0 24px rgba(255,200,61,.5)"></div></div>'
            f'<div class="mut" style="position:absolute;left:70px;bottom:120px;font-size:42px;font-weight:700">{brand.HANDLE}</div></div>')


def make_cover(p, pg):
    n = int(p["id"]); tmp = f"/tmp/ccover{n}"; os.makedirs(tmp, exist_ok=True)
    f = f"{tmp}/cover.html"
    open(f, "w").write('<!doctype html><html lang="ko"><head><meta charset="utf-8">' + CSS + '</head><body>' + cover_html(p) + '</body></html>')
    pg.goto("file://" + f); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(200)
    pg.evaluate("()=>{const b=document.getElementById('box'),t=document.getElementById('t');let s=parseInt(getComputedStyle(t).fontSize);"
                "while(s>100&&(t.scrollWidth>b.clientWidth)){s-=8;t.style.fontSize=s+'px'}}")
    over = pg.evaluate("(()=>{const b=document.getElementById('box');return Math.max(b.scrollHeight-b.clientHeight,0)})()")
    png = f"{tmp}/cover.png"
    pg.screenshot(path=png, clip={"x": 0, "y": 0, "width": W, "height": H})
    out = os.path.join(ROOT, "reels", f"S{n}.jpg")
    S.sh(["ffmpeg", "-y", "-loglevel", "error", "-i", png, "-q:v", "2", out])
    print(f"cover {out} {os.path.getsize(out)//1024}KB")
    return [f"COVER OVERFLOW S{n}"] if over > 4 else []


def header_html(badge):
    return (f'<div class="cv" style="background:transparent"><div style="position:absolute;left:70px;right:70px;top:150px;display:flex;justify-content:space-between;align-items:center">'
            f'<div style="display:flex;align-items:center;gap:18px;font-size:44px;font-weight:900">{brand.mono(56)}{brand.NAME}</div>'
            f'<div class="mut" style="font-size:40px;font-weight:700;border:2px solid rgba(255,255,255,.18);border-radius:999px;padding:10px 28px">{badge}</div></div></div>')


def sub_html(text, hl):
    t = text
    for w in sorted(hl or [], key=len, reverse=True):
        t = t.replace(w, f"\u0001{w}\u0002")
    t = t.replace("\u0001", "<b>").replace("\u0002", "</b>")
    return f'<div class="cv" style="background:transparent"><div class="sub">{t}</div></div>'


def build(p, pg):
    n = int(p["id"]); v = p.get("voice", {})
    sid, speed, tempo = v.get("sid", 0), v.get("speed", 1.0), v.get("tempo", 1.0)
    tmp = f"/tmp/clean{n}"; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)

    def shot(body, path):
        f = path + ".html"
        open(f, "w").write('<!doctype html><html lang="ko"><head><meta charset="utf-8">' + CSS + '</head><body>' + body + '</body></html>')
        pg.goto("file://" + f); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(120)
        pg.screenshot(path=path, clip={"x": 0, "y": 0, "width": W, "height": H}, omit_background=True)
        return pg.evaluate("(()=>{const s=document.querySelector('.stage')||document.querySelector('.sub');if(!s)return 0;return Math.max(s.scrollHeight-s.clientHeight,s.scrollWidth-s.clientWidth)})()")

    problems, segs_all, wavs, raw, keyflags = [], [], [], [], []
    t_line = 0.0
    for i, ln in enumerate(p["lines"]):
        w0 = f"{tmp}/l{i:02d}.wav"; S.tts(ln["say"], w0, sid, speed); raw.append(w0)
        w = f"{tmp}/p{i:02d}.wav"
        trim = "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"
        pad = ln.get("pause", GAP)
        S.sh(["ffmpeg", "-y", "-loglevel", "error", "-i", w0, "-af", f"{trim},atempo={tempo},adelay=120|120,apad=pad_dur={pad}", "-ar", "44100", "-ac", "2", w])
        d = S.dur(w); wavs.append(w)
        chunks = [c.strip() for c in ln.get("sub", ln["say"]).split("|") if c.strip()]
        scenes = ln["scene"] if isinstance(ln["scene"], list) else [ln["scene"]]
        tot = sum(len(S.norm(c)) or 1 for c in chunks)
        bounds, t0 = [], 0.0
        for j, c in enumerate(chunks):
            t1 = d if j == len(chunks) - 1 else t0 + d * (len(S.norm(c)) or 1) / tot
            bounds.append((t0, t1)); t0 = t1
        if len(scenes) == len(chunks):
            segs = [(scenes[j], bounds[j][0], bounds[j][1]) for j in range(len(chunks))]
        else:
            segs = [(scenes[k], d * k / len(scenes), d * (k + 1) / len(scenes)) for k in range(len(scenes))]
        subs = []
        for j, c in enumerate(chunks):
            sp = f"{tmp}/t{i:02d}_{j}.png"
            if shot(sub_html(c, ln.get("hl")), sp) > 4:
                problems.append(f"SUB OVERFLOW S{n} line {i}")
            subs.append((sp, t_line + bounds[j][0], t_line + bounds[j][1]))
        for k, (sc, a0, a1) in enumerate(segs):
            img = f"{tmp}/s{i:02d}_{k}.png"
            if shot(scene_html(sc, n + i + k), img) > 4:
                problems.append(f"SCENE OVERFLOW S{n} line {i}")
            segs_all.append((img, t_line + a0, t_line + a1, subs if k == 0 else []))
            keyflags.append(to_clean(sc)["type"] in ("stat", "chapter", "compare"))
        t_line += d
    total = t_line
    # 장면 클립(디졸브 겹침만큼 길게, 자막은 클립 안에서 얹음) → xfade 로 이어 붙임
    allsubs = [s for (_, _, _, ss) in segs_all for s in ss]
    key = [k for k in keyflags]
    clips = []
    for q, (img, a0, a1, _) in enumerate(segs_all):
        dd = (a1 - a0) + (XF if q < len(segs_all) - 1 else 0)
        frames = max(2, int(round(dd * FPS)))
        z = f"1.0+0.045*on/{frames}" if q % 2 == 0 else f"1.045-0.045*on/{frames}"
        inputs = ["-loop", "1", "-i", img]
        filt = [f"[0:v]scale={W*2}:{H*2},zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS}[b0]"]
        last, idx = "b0", 1
        if q > 0 and key[q]:
            inputs += ["-framerate", str(FPS), "-i", f"{slash_frames()}/s%02d.png"]
            filt.append(f"[{last}][{idx}:v]overlay=0:0:eof_action=pass[b{idx}]"); last = f"b{idx}"; idx += 1
        for (sp, ta, tb) in allsubs:
            la, lb = max(ta, a0) - a0, min(tb, a1) - a0
            if lb <= la:
                continue
            inputs += ["-i", sp]
            filt.append(f"[{last}][{idx}:v]overlay=0:0:enable='between(t,{la:.3f},{lb:.3f})'[b{idx}]"); last = f"b{idx}"; idx += 1
        c = f"{tmp}/c{q:03d}.mp4"
        S.sh(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filt), "-map", f"[{last}]",
              "-frames:v", str(frames), "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", c])
        clips.append((c, a0, a1))
    inputs, filt, last = [], [], "0:v"
    for (c, a0, a1) in clips:
        inputs += ["-i", c]
    for q in range(1, len(clips)):
        filt.append(f"[{last}][{q}:v]xfade=transition=fade:duration={XF}:offset={clips[q][1]:.3f}[x{q}]"); last = f"x{q}"
    open(f"{tmp}/x.txt", "w").write(";".join(filt))
    S.sh(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex_script", f"{tmp}/x.txt",
          "-map", f"[{last}]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", f"{tmp}/v.mp4"])
    c0 = p.get("cover") or {}
    shot(header_html(c0.get("badge") or c0.get("kicker") or "1분 판례"), f"{tmp}/head.png")
    inputs = ["-i", f"{tmp}/v.mp4", "-i", f"{tmp}/head.png"]
    filt = ["[0:v][1:v]overlay=0:0[h0]", f"[h0]drawbox=x=70:y=255:w=940:h=6:color=white@0.12:t=fill,drawbox=x=70:y=255:w='940*t/{total:.2f}':h=6:color=0xFFC83D@1:t=fill[h1]"]
    last, idx = "h1", 2
    open(f"{tmp}/a.txt", "w").write("".join(f"file '{w}'\n" for w in wavs))
    S.sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{tmp}/a.txt", "-c:a", "pcm_s16le", f"{tmp}/a.wav"])
    open(f"{tmp}/f.txt", "w").write(";".join(filt))
    out = os.path.join(ROOT, "reels", f"S{n}.mp4")
    S.sh(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-i", f"{tmp}/a.wav", "-filter_complex_script", f"{tmp}/f.txt",
          "-map", f"[{last}]", "-map", f"{idx}:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS),
          "-c:a", "aac", "-b:a", "160k", "-t", f"{total:.3f}", "-movflags", "+faststart", out])
    r16 = []
    for w0 in raw:
        o = w0.replace(".wav", "_16k.wav"); S.sh(["ffmpeg", "-y", "-loglevel", "error", "-i", w0, "-ar", "16000", "-ac", "1", o]); r16.append(o)
    for i, (ln, hrd) in enumerate(zip(p["lines"], S.asr(r16))):
        s = S.similarity(ln["say"], hrd)
        if s < 0.8:
            problems.append(f"PRONUNCIATION S{n} line {i} ({s:.2f}): '{ln['say']}' -> '{hrd}'")
    print(f"rendered {out} {total:.1f}s {os.path.getsize(out)//1024}KB")
    problems += make_cover(p, pg)
    return problems


def main():
    args = sys.argv[1:]
    data = json.load(open(args[0])); only = {int(x) for x in args[1:]}
    from playwright.sync_api import sync_playwright
    problems = []
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox", "--allow-file-access-from-files"])
        pg = br.new_page(viewport={"width": W, "height": H})
        for p in data["posts"]:
            if p.get("type") == "short" and (not only or int(p["id"]) in only):
                problems += build(p, pg)
        br.close()
    for x in problems:
        print(x)
    sys.exit(1 if any(not x.startswith("PRONUNCIATION") for x in problems) else 0)


if __name__ == "__main__":
    main()
