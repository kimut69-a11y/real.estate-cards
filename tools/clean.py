#!/usr/bin/env python3
"""경매해부학 '클린' 스타일 숏폼 제작기 (9:16, 1080x1920, AI 나레이션) — 2026-12-16 시안.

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
.bg{position:absolute;inset:0;background:radial-gradient(ellipse 90%% 55%% at 50%% 38%%,#1B2230 0%%,%(bg)s 70%%)}
.stage{position:absolute;left:70px;right:70px;top:300px;height:1000px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:34px;text-align:center}
.mut{color:%(m)s}
.sub{position:absolute;left:80px;right:80px;top:1400px;text-align:center;font-weight:700;font-size:58px;line-height:1.42;color:#fff;text-shadow:0 4px 18px rgba(0,0,0,.6)}
.sub b{color:%(a)s;font-weight:800}
</style>""" % {"r": ROOT, "bg": BG, "m": MUTED, "t": TXT, "a": ACC}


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
                f'<div style="font-size:{sc.get("size",150)}px;font-weight:900;line-height:1.05;color:{sc.get("accent",TXT)}">{sc["value"]}</div>'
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
        k = f'<div style="font-size:52px;font-weight:800;color:{ACC}">{sc["kicker"]}</div>' if sc.get("kicker") else ""
        body = f'{k}<div style="font-size:{sc.get("size",104)}px;font-weight:900;line-height:1.25">{sc["text"]}</div>'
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
        body = (f'<div style="font-size:{sc.get("size",96)}px;font-weight:900;line-height:1.28">{sc["text"]}</div>'
                f'<div style="margin-top:20px;background:{ACC};color:#111;border-radius:999px;padding:26px 56px;font-size:50px;font-weight:900">{sc.get("sub","팔로우")}</div>')
    else:
        raise ValueError(t)
    return f'<div class="cv"><div class="bg"></div><div class="stage">{body}</div></div>'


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

    problems, segs_all, wavs, raw = [], [], [], []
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
        t_line += d
    total = t_line
    # 장면 클립(디졸브 겹침만큼 길게, 자막은 클립 안에서 얹음) → xfade 로 이어 붙임
    allsubs = [s for (_, _, _, ss) in segs_all for s in ss]
    clips = []
    for q, (img, a0, a1, _) in enumerate(segs_all):
        dd = (a1 - a0) + (XF if q < len(segs_all) - 1 else 0)
        frames = max(2, int(round(dd * FPS)))
        z = f"1.0+0.045*on/{frames}" if q % 2 == 0 else f"1.045-0.045*on/{frames}"
        inputs = ["-loop", "1", "-i", img]
        filt = [f"[0:v]scale={W*2}:{H*2},zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS}[b0]"]
        last, idx = "b0", 1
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
    shot(header_html((p.get("cover") or {}).get("badge", brand.NAME)), f"{tmp}/head.png")
    inputs = ["-i", f"{tmp}/v.mp4", "-i", f"{tmp}/head.png"]
    filt = ["[0:v][1:v]overlay=0:0[h0]", f"[h0]drawbox=x=70:y=255:w=940:h=6:color=white@0.12:t=fill,drawbox=x=70:y=255:w='940*t/{total:.2f}':h=6:color=0xC6F432@1:t=fill[h1]"]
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
    problems += S.make_cover(p, pg)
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
