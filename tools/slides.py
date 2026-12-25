#!/usr/bin/env python3
"""경매해부학 '슬라이드 해설' 영상 제작기 — 정보 패널이 하나씩 나타나는 공략 영상 스타일 (2026-12-16).

참고 스타일: 남색 그라데이션 배경 + 상단 챕터 탭 + '01 | 제목 [태그]' + 색 테두리 패널 + 노란 굵은 숫자
+ 하단 '참고/TIP/주의' 강조 바. 장면은 어둡게 넘어가고(fadeblack), 요소는 나레이션에 맞춰 하나씩 떠오름.

사용법: python3 tools/slides.py <json> [id ...]
  게시물: {"id", "type": "short", "style": "slides", "badge": "실제 낙찰 결과", "tabs": [...],
           "size": [1080, 1920](기본 세로, 유튜브는 [1920,1080]), "voice": {"speed":1.0,"tempo":1.0},
           "slides": [{"tab": 0, "no": "01", "title": "결과부터", "tag": "12월 7일 매각", "tag_color": "yellow|red|green|blue",
                       "lines": [{"say": "읽을 문장(숫자 한글)"}, ...],
                       "body": "<HTML>",   # class="r" 요소는 data-at="문장번호"(+ data-d="초") 때 나타남, class="grow" 막대는 --w 까지 자람
                       "note": {"label": "참고", "text": "...", "color": "yellow|red|green", "at": 1}}]}
  컴포넌트 클래스: panel(+ blue|yellow|green|red|plain), num(Oswald 숫자), y/g/b/rd(글자색), mut(회색), chip, row, bar>grow, photo
결과: reels/S{id}.mp4 (+ 썸네일은 shorts.py 표지 규칙, cover 필드)
"""
import json, os, sys, shutil, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shorts as S  # noqa: E402
from emoji import emoji_html  # noqa: E402

ROOT, FPS = S.ROOT, 30
XF = 0.5     # 장면 전환(어둡게) 길이
LEAD = 0.6   # 장면 시작 후 첫 문장까지
GAP = 0.3    # 문장 사이
TAIL = 0.5   # 마지막 문장 뒤

COLORS = {"yellow": "#FFC83D", "green": "#3DDC97", "blue": "#4D8DFF", "red": "#FF4D5E"}

CSS = """<style>
@font-face{font-family:'PRT';src:url('file://%(r)s/fonts/PretendardVariable.ttf');font-weight:100 900}
@font-face{font-family:'OSW';src:url('file://%(r)s/fonts/Oswald-700.woff2')}
@font-face{font-family:'EMJ';src:url('file://%(r)s/fonts/NotoColorEmoji.ttf')}
*{box-sizing:border-box;margin:0}
html,body{background:#070B16}
.cv{position:relative;overflow:hidden;font-family:'PRT','EMJ',sans-serif;color:#F2F5FA;word-break:keep-all;letter-spacing:-.5px;
 background:radial-gradient(ellipse 80%% 60%% at 50%% 0%%,#16224A 0%%,#0B1126 55%%,#070B16 100%%)}
.grid{position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.025) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.025) 1px,transparent 1px);background-size:60px 60px}
.pt{position:absolute;border-radius:50%%;background:#FFD66B;animation:drift 18s linear infinite}
@keyframes drift{from{transform:translateY(0)}to{transform:translateY(-220px)}}
.y{color:#FFC83D}.g{color:#3DDC97}.b{color:#6FA4FF}.rd{color:#FF5A69}.mut{color:#8E9AB8}
.num{font-family:'OSW','PRT';font-weight:700;letter-spacing:0}
.chip{display:inline-flex;align-items:center;border-radius:999px;font-weight:800;padding:6px 20px;border:2px solid #FFC83D;color:#FFC83D;background:rgba(255,200,61,.08);white-space:nowrap}
.panel{border-radius:26px;border:3px solid rgba(255,255,255,.12);background:rgba(20,28,52,.72);padding:28px 34px}
.panel.blue{border-color:#4D8DFF;background:rgba(32,58,120,.35)}.panel.yellow{border-color:#FFC83D;background:rgba(120,90,20,.22)}
.panel.green{border-color:#3DDC97;background:rgba(20,100,70,.22)}.panel.red{border-color:#FF4D5E;background:rgba(120,20,40,.25)}
.row{display:flex;align-items:center;justify-content:space-between;gap:20px}
.bar{height:44px;border-radius:12px;background:rgba(255,255,255,.05);overflow:hidden}
.grow{height:100%%;border-radius:12px;width:var(--w);animation:grow .9s cubic-bezier(.2,.8,.2,1) both}
@keyframes grow{from{width:0}to{width:var(--w)}}
.r{animation:rise .55s cubic-bezier(.2,.8,.2,1) both}
@keyframes rise{from{opacity:0;transform:translateY(28px)}to{opacity:1;transform:none}}
.photo{border-radius:26px;overflow:hidden;background-size:cover;background-position:center;border:3px solid rgba(255,255,255,.14)}
.lab{position:absolute;left:22px;bottom:22px;font-size:40px;font-weight:900;padding:8px 24px;border-radius:14px;color:#fff}
</style>""" % {"r": ROOT}


def particles(w, h, n=26, seed=3):
    import random
    rnd = random.Random(seed); out = ""
    for _ in range(n):
        s = rnd.choice([3, 4, 5, 6]); x = rnd.randint(0, w); y = rnd.randint(0, h + 200); o = rnd.uniform(.15, .55); d = -rnd.uniform(0, 18)
        out += f'<div class="pt" style="left:{x}px;top:{y}px;width:{s}px;height:{s}px;opacity:{o:.2f};animation-delay:{d:.1f}s"></div>'
    return out


def slide_html(p, sl, starts, W, H):
    vert = H > W
    tabs = "".join(f'<span style="font-size:{30 if vert else 26}px;font-weight:700;padding:8px {18 if vert else 16}px;border-radius:12px;'
                   + ('border:2px solid #FFC83D;color:#FFC83D;background:rgba(255,200,61,.1)' if k == sl.get("tab") else 'background:rgba(255,255,255,.06);color:#9AA6C4')
                   + f'">{t}</span>' for k, t in enumerate(p.get("tabs", [])))
    tc = COLORS.get(sl.get("tag_color", "yellow"))
    tag = (f'<span class="chip" style="font-size:{34 if vert else 30}px;border-color:{tc};color:{tc};background:{tc}14">{sl["tag"]}</span>') if sl.get("tag") else ""
    pad = 70 if vert else 140
    top = 190 if vert else 40
    head = (f'<div style="position:absolute;left:{pad}px;right:{pad}px;top:{top}px" class="row">'
            f'<span class="chip" style="font-size:{36 if vert else 30}px;color:#fff;border-color:#FFC83D;background:rgba(0,0,0,.25)">{p.get("badge_emoji","🔨")}&nbsp;{p.get("badge","")}</span>'
            f'<span style="font-size:{34 if vert else 28}px;font-weight:900;padding:8px 24px;border-radius:999px;background:rgba(0,0,0,.35);border:2px solid rgba(255,255,255,.12)">{p.get("brand","경매해부학")}</span></div>'
            + (f'<div style="position:absolute;left:{pad}px;right:{pad}px;top:{top + 90}px;display:flex;gap:10px;flex-wrap:wrap">{tabs}</div>' if vert else
             f'<div style="position:absolute;right:{pad + 230}px;top:{top + 2}px;display:flex;gap:8px;justify-content:flex-end">{tabs}</div>'))
    ttop = top + (180 if vert else 80)
    title = (f'<div class="r" style="position:absolute;left:{pad}px;right:{pad}px;top:{ttop}px;display:flex;align-items:center;gap:22px;animation-delay:.1s">'
             f'<span class="num y" style="font-size:{86 if vert else 72}px;line-height:1">{sl.get("no","")}</span>'
             f'<span style="width:3px;height:{70 if vert else 60}px;background:rgba(255,255,255,.18)"></span>'
             f'<span style="font-size:{72 if vert else 62}px;font-weight:900;line-height:1.1">{sl.get("title","")}</span>{tag}</div>')
    btop = ttop + (150 if vert else 110)
    nh = 150 if vert else 120
    bbot = H - (330 if vert else (150 if p.get("subtitles") else 62))  # 세로: 아래 인스타 UI 영역 피함 / 가로 자막: 아래 자막 띠
    bh = bbot - btop - nh - 30
    z = sl.get("zoom", p.get("zoom", 1.2 if vert else 1.0))
    body = (f'<div style="position:absolute;left:{pad}px;right:{pad}px;top:{btop}px;height:{bh}px">'
            f'<div class="fit" data-bw="{W - 2 * pad}" data-bh="{bh}" style="zoom:{z};width:{(W - 2 * pad) / z:.1f}px;height:{bh / z:.1f}px;display:flex;flex-direction:column;justify-content:center;gap:26px">{sl.get("body","")}</div></div>')
    note = ""
    if sl.get("note"):
        n = sl["note"]; c = COLORS.get(n.get("color", "yellow"))
        note = (f'<div class="r" data-at="{n.get("at",0)}" style="position:absolute;left:{pad}px;right:{pad}px;top:{bbot - nh}px;height:{nh}px;border:3px solid {c};border-radius:24px;'
                f'background:{c}12;display:flex;align-items:center;gap:24px;padding:0 34px">'
                f'<span style="flex:none;background:{c};color:#111;font-weight:900;font-size:{36 if vert else 32}px;padding:8px 20px;border-radius:12px">{n.get("label","참고")}</span>'
                f'<span style="font-size:{42 if vert else 38}px;font-weight:800;line-height:1.3">{n["text"]}</span></div>')
    html = (f'<div class="cv" style="width:{W}px;height:{H}px"><div class="grid"></div>{particles(W, H)}{head}{title}{body}{note}</div>')
    js = ("(st)=>{document.querySelectorAll('[data-at]').forEach(e=>{const k=+e.dataset.at, d=+(e.dataset.d||0);"
          "const t=(st[Math.min(k,st.length-1)]||0)+d; e.style.animationDelay=t+'s'; e.querySelectorAll('.grow').forEach(g=>g.style.animationDelay=(t+.15)+'s')});"
          "const a=document.getAnimations().filter(x=>x.effect.getTiming().iterations!==Infinity);return a.map(x=>x.effect.getTiming().delay+x.effect.getTiming().duration).filter(v=>isFinite(v)).reduce((m,v)=>Math.max(m,v),0)/1000}")
    return html, js


def build(p, pg):
    n = int(p["id"]); W, H = p.get("size", [1080, 1920]); v = p.get("voice", {})
    sid, speed, tempo = v.get("sid", 0), v.get("speed", 1.0), v.get("tempo", 1.0)
    tmp = f"/tmp/slides{n}"; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    pg.set_viewport_size({"width": W, "height": H})
    problems, clips, auds, raw, says, subs = [], [], [], [], [], []
    t_abs = 0.0
    for si, sl in enumerate(p["slides"]):
        # 음성
        starts, t = [], LEAD
        parts = [f"{tmp}/sil_lead.wav"]
        S.sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", f"{LEAD}", parts[0]])
        for li, ln in enumerate(sl["lines"]):
            w0 = f"{tmp}/l{si:02d}_{li}.wav"; S.tts(ln["say"], w0, sid, speed); raw.append(w0); says.append(ln["say"])
            w = f"{tmp}/p{si:02d}_{li}.wav"
            trim = "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"
            pad = TAIL if li == len(sl["lines"]) - 1 else ln.get("pause", GAP)
            S.sh(["ffmpeg", "-y", "-loglevel", "error", "-i", w0, "-af", f"{trim},atempo={tempo},apad=pad_dur={pad}", "-ar", "44100", "-ac", "2", w])
            dw = S.dur(w)
            if p.get("subtitles"):
                chunks = [c.strip().rstrip(" ,.!…·") for c in ln.get("sub", ln["say"]).split("|") if c.strip()]  # 자막 끝 문장부호 제거(? 는 유지)
                speech = max(0.3, dw - pad); tot = sum(len(S.norm(c)) or 1 for c in chunks); c0 = 0.0
                for j, c in enumerate(chunks):
                    c1 = speech if j == len(chunks) - 1 else c0 + speech * (len(S.norm(c)) or 1) / tot
                    subs.append((c, ln.get("hl"), t_abs + t + c0, t_abs + t + (c1 + 0.25 if j == len(chunks) - 1 else c1))); c0 = c1
            starts.append(t); t += dw; parts.append(w)
        ds = t
        a = f"{tmp}/a{si:02d}.wav"
        open(f"{tmp}/al.txt", "w").write("".join(f"file '{x}'\n" for x in parts))
        S.sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{tmp}/al.txt", "-c:a", "pcm_s16le", a]); auds.append(a)
        # 화면: 애니메이션을 시간별로 멈춰 프레임 캡처
        html, js = slide_html(p, sl, starts, W, H)
        f = f"{tmp}/s{si:02d}.html"
        open(f, "w").write('<!doctype html><html lang="ko"><head><meta charset="utf-8">' + CSS
                           + '<style>*{animation-play-state:paused!important}</style></head><body>' + html + '</body></html>')  # 처음부터 멈춰 둠(캡처 전에 재생되면 아직 안 나올 요소가 흐리게 남음)
        pg.goto("file://" + f); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(150)
        fitz = pg.evaluate("()=>{const e=document.querySelector('.fit');if(!e)return 0;const BW=+e.dataset.bw,BH=+e.dataset.bh;let z=parseFloat(e.style.zoom)||1;"
                           "const set=v=>{e.style.zoom=v;e.style.width=(BW/v)+'px';e.style.height=(BH/v)+'px'};let n=0;"
                           "while(n<20&&(e.scrollHeight>e.clientHeight+2||e.scrollWidth>e.clientWidth+2)){z-=0.03;set(z);n++}return z}")
        tmax = min(pg.evaluate(js, starts), 60)
        pg.evaluate("()=>document.getAnimations().forEach(a=>a.pause())")
        fd = f"{tmp}/f{si:02d}"; os.makedirs(fd)
        dur_v = ds + (XF if si < len(p["slides"]) - 1 else 0)
        nfr = int(round(dur_v * FPS))
        cap = min(nfr, int((min(tmax, ds) + 0.1) * FPS) + 1)
        for k in range(cap):
            pg.evaluate(f"()=>document.getAnimations().forEach(a=>{{a.currentTime={k * 1000 / FPS:.1f}}})")
            pg.screenshot(path=f"{fd}/{k:05d}.jpg", type="jpeg", quality=92, clip={"x": 0, "y": 0, "width": W, "height": H})
        over = pg.evaluate("(()=>{let o=0;document.querySelectorAll('.cv *:not(.pt)').forEach(e=>{const r=e.getBoundingClientRect();if(r.right>%d+2||r.bottom>%d+2)o++});return o})()" % (W, H))
        if over:
            problems.append(f"OVERFLOW S{n} slide {si} ({over})")
        c = f"{tmp}/c{si:02d}.mp4"
        S.sh(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{fd}/%05d.jpg", "-vf", f"tpad=stop_mode=clone:stop_duration={max(0, (nfr - cap) / FPS):.3f}",
              "-frames:v", str(nfr), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS), c])
        clips.append((c, t_abs)); t_abs += ds
        print(f"slide {si} {ds:.1f}s", flush=True)
    total = t_abs
    inputs, filt, last = [], [], "0:v"
    for c, _ in clips:
        inputs += ["-i", c]
    for q in range(1, len(clips)):
        filt.append(f"[{last}][{q}:v]xfade=transition=fadeblack:duration={XF}:offset={clips[q][1]:.3f}[x{q}]"); last = f"x{q}"
    open(f"{tmp}/x.txt", "w").write(";".join(filt) if filt else "[0:v]null[x0]")
    if not filt:
        last = "x0"
    open(f"{tmp}/aa.txt", "w").write("".join(f"file '{x}'\n" for x in auds))
    S.sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{tmp}/aa.txt", "-c:a", "pcm_s16le", f"{tmp}/a.wav"])
    out = os.path.join(ROOT, "reels", f"S{n}.mp4")
    nin = len(clips)
    if subs:
        fs = 46 if W > H else 54
        txt = [";".join(filt) if filt else "[0:v]null[x0]"]
        for k, (c, hl, ta, tb) in enumerate(subs):
            for w_ in sorted(hl or [], key=len, reverse=True):
                c = c.replace(w_, f"<b>{w_}</b>")
            sp = f"{tmp}/sub{k:03d}.png"
            html = (f'<div style="width:{W}px;height:{H}px;position:relative">'
                    f'<div style="position:absolute;left:0;right:0;bottom:{34 if W > H else 360}px;text-align:center">'
                    f'<span style="display:inline-block;max-width:{W - 240}px;background:rgba(0,0,0,.72);color:#fff;font-family:PRT,EMJ;font-weight:700;font-size:{fs}px;'
                    f'line-height:1.35;padding:12px 30px;border-radius:14px;letter-spacing:-.5px">{c}</span></div></div>')
            f = sp + ".html"
            open(f, "w").write('<!doctype html><html lang="ko"><head><meta charset="utf-8">' + CSS.replace("html,body{background:#070B16}", "html,body{background:transparent}") +
                               '<style>b{color:#FFC83D;font-weight:800}</style></head><body>' + html + '</body></html>')
            pg.goto("file://" + f); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(60)
            pg.screenshot(path=sp, clip={"x": 0, "y": 0, "width": W, "height": H}, omit_background=True)
            inputs += ["-i", sp]
            txt.append(f"[{last}][{nin}:v]overlay=0:0:enable='between(t,{ta:.3f},{tb:.3f})'[u{k}]"); last = f"u{k}"; nin += 1
        open(f"{tmp}/x.txt", "w").write(";".join(txt))
    S.sh(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-i", f"{tmp}/a.wav", "-filter_complex_script", f"{tmp}/x.txt",
          "-map", f"[{last}]", "-map", f"{nin}:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
          "-c:a", "aac", "-b:a", "160k", "-t", f"{total:.3f}", "-movflags", "+faststart", out])
    r16 = []
    for w0 in raw:
        o = w0.replace(".wav", "_16k.wav"); S.sh(["ffmpeg", "-y", "-loglevel", "error", "-i", w0, "-ar", "16000", "-ac", "1", o]); r16.append(o)
    for i, (say, hrd) in enumerate(zip(says, S.asr(r16))):
        s = S.similarity(say, hrd)
        if s < 0.8:
            problems.append(f"PRONUNCIATION S{n} #{i} ({s:.2f}): '{say}' -> '{hrd}'")
    print(f"rendered {out} {total:.1f}s {os.path.getsize(out)//1024}KB")
    if p.get("cover"):
        pg.set_viewport_size({"width": S.W, "height": S.H})
        problems += S.make_cover(p, pg)
    return problems


def main():
    args = sys.argv[1:]
    data = json.loads(open(args[0]).read().replace("{ROOT}", ROOT)); only = {int(x) for x in args[1:]}
    from playwright.sync_api import sync_playwright
    problems = []
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox", "--allow-file-access-from-files"])
        pg = br.new_page(viewport={"width": 1080, "height": 1920})
        for p in data["posts"]:
            if p.get("style") == "slides" and (not only or int(p["id"]) in only):
                problems += build(p, pg)
        br.close()
    for x in problems:
        print(x)
    sys.exit(1 if any(not x.startswith("PRONUNCIATION") for x in problems) else 0)


if __name__ == "__main__":
    main()
