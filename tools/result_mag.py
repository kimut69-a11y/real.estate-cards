#!/usr/bin/env python3
"""경매 결과 해부 카드 — 매거진 스타일(2026-12-24 사용자 확정, 이후 결과 카드 기본).
미색 바탕 · 큰 가는 숫자(01~07) 제목 · 짧은 '~다' 문장 · 노랑 형광펜 · 흰 숫자 카드, 강조색은 채널 남색·노랑,
표지·2장의 순이익 금액만 빨강(후킹). cards.py 가 type auction_result 를 이 모듈로 렌더한다("style": "classic" 이면 예전 카드).

장 구성(8~10장): 1 표지(사진 + 제목 + '팔면 남는 돈' 상자) → 2 숫자 카드 4개 → [3 입지(지도)] → 물건 → 권리 → 유찰 흐름 →
낙찰 결과 → 시세 비교 → [지금 팔면 얼마 남나(남색)] → 한 줄 정리. [ ] 는 자료가 있을 때만.
본문 문장은 카드 JSON 값으로만 만든다(추정·지어낸 사실 없음). 순이익은 cards.profit_calc."""
import os, re
import brand

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BG, INK, SUB, RED, HL = "#F4EFEA", "#161412", "#5E5753", "#C8372D", "#FFDB73"
NAVY, YEL = brand.NAVY, brand.YELLOW

CSS = f"""<style>
@font-face{{font-family:'Pretendard';src:url('file://{ROOT}/fonts/PretendardVariable.ttf');font-weight:100 900}}
*{{box-sizing:border-box}}
body{{margin:0;font-family:'Pretendard',sans-serif;word-break:keep-all;letter-spacing:-0.02em}}
.pg{{position:relative;width:1080px;height:1350px;overflow:hidden;background:{BG};color:{INK};padding:70px 84px 64px}}
.head{{display:flex;align-items:center;gap:12px;font-size:26px;font-weight:800;letter-spacing:0}}
.pill{{position:absolute;top:56px;right:64px;background:rgba(80,72,68,.85);color:#fff;font-size:30px;font-weight:500;padding:12px 26px;border-radius:999px;letter-spacing:0}}
.no{{display:flex;align-items:center;gap:26px;margin-top:56px}}
.no b{{font-size:150px;font-weight:300;line-height:.9;letter-spacing:-0.04em;flex:none}}
.no span{{font-size:58px;font-weight:800;line-height:1.18}}
.body{{font-size:33px;line-height:1.78;color:#2B2724;margin-top:36px}}
.body strong{{font-weight:800;color:{INK}}}
.hl{{background:linear-gradient(transparent 52%,{HL} 52%);font-weight:600}}
.img{{border-radius:26px;overflow:hidden;position:relative;background:#ddd}}
.img img{{width:100%;height:100%;object-fit:cover;display:block}}
.cap{{position:absolute;right:18px;bottom:14px;font-size:20px;color:#fff;font-weight:600;text-shadow:0 1px 6px rgba(0,0,0,.7)}}
.foot{{position:absolute;left:84px;right:84px;bottom:52px;display:flex;justify-content:space-between;font-size:22px;color:#8A817C;font-weight:600;letter-spacing:0}}
.card{{background:#fff;border:2px solid #E7DFD8;border-radius:22px;padding:30px 34px}}
.card b{{display:block;font-size:66px;font-weight:800;line-height:1.1;letter-spacing:-0.03em;white-space:nowrap}}
.card span{{display:block;font-size:25px;color:{SUB};line-height:1.55;margin-top:10px}}
table{{width:100%;border-collapse:collapse;font-size:31px}}
td{{padding:22px 0;border-bottom:2px solid #E2D9D1}}
td.r{{text-align:right;font-weight:800}}
table.tall td{{padding:30px 0}}
.fit{{white-space:nowrap}}
.dark{{background:{NAVY};color:#F4EFEA}}
.dark .body{{color:#D9DEEB}} .dark .body strong{{color:#fff}} .dark td{{border-color:#33457A}}
.dark .foot{{color:#8E9AC0}}
</style>"""

# 렌더 직전에 실행: .fit 줄이 부모 폭을 넘으면 글자를 줄인다
FIT_JS = """(()=>{for(const e of document.querySelectorAll('.fit')){let f=parseFloat(getComputedStyle(e).fontSize);const ps=getComputedStyle(e.parentElement);const w=e.parentElement.clientWidth-parseFloat(ps.paddingLeft)-parseFloat(ps.paddingRight);while(e.scrollWidth>w&&f>30){f-=2;e.style.fontSize=f+'px'}}})()"""
# 넘침 검사: 본문(절대 위치·사진 상자 제외)이 바닥글(1262px)을 넘거나 가로로 넘치면 문제
CHECK_JS = """(()=>{const r=document.querySelector('.pg');let m=0,x=0;for(const e of r.querySelectorAll('*')){if(e.closest('.img'))continue;let a=e,skip=false;while(a&&a!==r){if(getComputedStyle(a).position==='absolute'){skip=true;break}a=a.parentElement}if(skip)continue;const b=e.getBoundingClientRect();m=Math.max(m,b.bottom);x=Math.max(x,b.right)}return [Math.round(m)-(+r.dataset.lim||1262)+1262,Math.round(x)]})()"""


def man(s):
    """'9억 1,800만' → 91800 (만원). 못 읽으면 None."""
    if s is None: return None
    s = str(s)
    e = re.search(r"(\d+)\s*억", s); m = re.search(r"([\d,]+)\s*만", s)
    if not e and not m: return None
    return (int(e.group(1)) * 10000 if e else 0) + (int(m.group(1).replace(",", "")) if m else 0)

def won(v_won):
    """원 → '2억 3,400만' / '265만'."""
    v = round(abs(v_won) / 1e4)
    e, m = divmod(v, 10000)
    return f"{e}억 {m:,}만" if e and m else f"{e}억" if e else f"{m:,}만"

def eok(v_man):
    """만원 → '9.18억' / '4,982만'."""
    if v_man >= 10000:
        return f"{v_man / 10000:.2f}".rstrip("0").rstrip(".") + "억"
    return f"{v_man:,}만"

def md(s):
    """'10/7' → '10월 7일'."""
    m = re.search(r"(\d{1,2})/(\d{1,2})", s or "")
    return f"{int(m.group(1))}월 {int(m.group(2))}일" if m else (s or "")

def split2(s):
    """제목을 가운데 띄어쓰기에서 두 줄로."""
    s = s.replace("<br>", " ").strip()
    if len(s) <= 9 or " " not in s: return s
    sp = [i for i, c in enumerate(s) if c == " "]
    i = min(sp, key=lambda k: abs(k - len(s) / 2))
    return s[:i] + "<br>" + s[i + 1:]


def cards(n, p, profit_input, profit_calc):
    case = p["case_no"].split()[-1]
    ov = {k: v for k, v in p.get("overview") or []}
    rt = {k: v for k, v in p.get("rights") or []}
    r = p.get("result") or {}
    hist = p.get("history") or []
    final = p.get("final") or []
    photo = os.path.join(ROOT, p["bg_image"]) if p.get("bg_image") and os.path.exists(os.path.join(ROOT, p["bg_image"])) else None
    loc = p.get("location") or {}
    mapf = os.path.join(ROOT, loc["map_image"]) if loc.get("map_image") and os.path.exists(os.path.join(ROOT, loc["map_image"])) else None

    win = man(r.get("winning_bid")) or next((x[2] for x in final if len(x) > 3 and x[3]), None)
    appr = man(ov.get("감정가")) or (final[0][2] if final else None)
    avg_row = next((x for x in final if str(x[0]).startswith("3개월 실거래")), None)
    ask_row = next((x for x in final if "호가" in str(x[0])), None)
    nb_m = re.search(r"\d+", str(r.get("bidders", "")))
    nb = int(nb_m.group()) if nb_m else None
    second = man(r.get("second"))
    fails = sum(1 for h in hist if "유찰" in h[2])
    last = hist[-1] if hist else None
    lowest = man(last[1].split(" (")[0]) if last else None
    def pct_of(h):
        m = re.search(r"\((\d+)%\)", h[1])
        if m: return int(m.group(1))
        v = man(h[1]); return round(v / appr * 100) if v and appr else None
    pct_last = pct_of(last) if last else None
    pi = profit_input(p)
    pr = profit_calc(pi) if pi else None
    net = pr["net"] if pr else None
    area_m = re.search(r"([\d.]+)\s*㎡", ov.get("면적", "") or p.get("sub", ""))
    area = area_m.group(1) if area_m else None
    floor_m = re.search(r"(\d+)\s*층", ov.get("면적", "") or p.get("sub", ""))
    floor = floor_m.group(0) if floor_m else ""

    pages = []  # (inner, dark, head, pill, foot)
    def add(inner, dark=False, head=True, pill=True, foot=True):
        pages.append((inner, dark, head, pill, foot))
    def no(k, title):
        return f'<div class="no"><b>{k:02d}</b><span>{title}</span></div>'
    sec = [0]
    def nx():
        sec[0] += 1; return sec[0]

    # 1 표지 -----------------------------------------------------------------
    t = p.get("title", "")
    lines = [x.strip() for x in t.split(",", 1)] if "," in t else [x.strip() for x in p.get("hook", t).split("<br>")]
    head_html = "".join(f'<div class="fit" style="font-size:92px">{x}</div>' for x in lines if x)
    box = ""
    if pr:
        gain = net >= 0
        box = f'''<div style="display:inline-flex;align-items:center;gap:44px;margin-top:36px;background:#fff;color:{INK};border-radius:26px;padding:28px 44px">
<div><div style="font-size:42px;font-weight:800">{'팔면 남는 돈' if gain else '팔면 손해'}</div><div style="font-size:25px;color:{SUB};margin-top:8px;line-height:1.4">3개월 실거래가 매도<br>비용 차감 · 세전</div></div>
<div style="font-size:112px;font-weight:900;color:{RED};letter-spacing:-0.04em;line-height:1;white-space:nowrap">{'+' if gain else '−'}{won(net)}원</div></div>'''
    bg = (f'<img src="file://{photo}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:saturate(.9)">'
          f'<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.25) 0%,rgba(0,0,0,0) 30%,rgba(0,0,0,.35) 55%,rgba(0,0,0,.86) 100%)"></div>') if photo else \
         f'<div style="position:absolute;inset:0;background:linear-gradient(160deg,{NAVY} 0%,#0E1838 100%)"></div>'
    add(f'''{bg}
<div style="position:absolute;left:84px;top:84px;border:2px solid rgba(255,255,255,.9);background:rgba(0,0,0,.35);color:#fff;font-size:30px;font-weight:700;padding:16px 26px;letter-spacing:0;display:flex;align-items:center;gap:14px">{brand.mono(36)}경매 결과 해부 · {case}</div>
<div class="abs" style="position:absolute;left:84px;right:84px;bottom:110px;color:#fff">
<div style="font-weight:800;line-height:1.16;letter-spacing:-0.04em">{head_html}</div>
{box}
<div style="font-size:31px;font-weight:500;margin-top:30px;opacity:.95">{p.get("sub", "")}</div>
</div>
<div style="position:absolute;left:84px;right:84px;bottom:46px;display:flex;justify-content:space-between;color:rgba(255,255,255,.75);font-size:22px;font-weight:600"><span>{brand.HANDLE}</span><span>{'사진: 법원경매정보 현황조사서' if photo else ''}</span></div>''',
        head=False, pill=False, foot=False)

    # 2 숫자 카드 -------------------------------------------------------------
    c = [f'<div class="card"><b>{r.get("winning_bid", "")}</b><span>실제 낙찰가<br>{r.get("rate", "")}</span></div>']
    if nb: c.append(f'<div class="card"><b>{nb}명</b><span>응찰자<br>{"2등은 " + r["second"] if r.get("second") else "&nbsp;"}</span></div>')
    if pct_last is not None:
        c.append(f'<div class="card"><b>{pct_last}%</b><span>{f"{fails}번 유찰 뒤 최저가" if fails else "첫 기일 최저가"}<br>{last[1].split(" (")[0]}</span></div>')
    if pr:
        c.append(f'<div class="card"><b style="color:{RED}">{"+" if net >= 0 else "−"}{won(net)}</b><span>3개월 시세에 팔면<br>세전 예상 {"순이익" if net >= 0 else "손실"}</span></div>')
    elif avg_row:
        c.append(f'<div class="card"><b>{eok(avg_row[2])}</b><span>3개월 실거래 평균<br>같은 면적</span></div>')
    c = c[:4]
    title2 = f"{eok(lowest)}에서 {eok(win)}까지" if lowest and win and lowest < win else f"감정가 {eok(appr)} → {eok(win)}" if appr and win else "숫자로 보는 결과"
    visual = (f'<div class="img" style="height:430px;margin-top:40px"><img src="file://{photo}" style="object-position:50% 35%"><div class="cap">사진: 법원경매정보</div></div>' if photo else
              f'<div class="img" style="height:430px;margin-top:40px"><img src="file://{mapf}" style="object-position:50% 40%"><div class="cap">지도 © OpenStreetMap</div></div>' if mapf else
              '<div style="height:240px"></div>')
    add(f'''{visual}
<div class="fit" style="font-size:60px;font-weight:800;margin-top:44px">{title2}</div>
<div style="font-size:28px;color:{SUB};margin-top:12px">최저가에서 낙찰가까지, 숫자 {len(c)}개로 보는 결과</div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:22px;margin-top:30px">{''.join(c)}</div>''')

    # 3 입지 -----------------------------------------------------------------
    pins = [x for x in loc.get("pins", []) if "x" in x and "y" in x]
    if mapf and pins:
        sc, ch = 888 / 1080, 720
        ys = [x["y"] for x in pins]
        cy0 = int(min(max(0, (min(ys) + max(ys)) / 2 - ch / 2), 1350 - ch))
        marks = ""
        for pin in pins:
            x, y = pin["x"] * sc, (pin["y"] - cy0) * sc
            col = NAVY if pin.get("main") else INK
            marks += f'''<div style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;transform:translate(-50%,-100%);display:flex;flex-direction:column;align-items:center">
<span style="background:{col};color:#fff;font-size:{26 if pin.get("main") else 24}px;font-weight:800;padding:10px 18px;border-radius:12px;white-space:nowrap;box-shadow:0 4px 12px rgba(0,0,0,.25)">{pin["label"]}</span>
<span style="width:0;height:0;border-left:10px solid transparent;border-right:10px solid transparent;border-top:14px solid {col}"></span></div>'''
        main = next((x["label"] for x in loc.get("pins", []) if x.get("main")), "")
        pts = "<br>".join(f'{t} · <strong>{d}</strong>' for _, t, d in loc.get("points", [])[:3])
        intro = " · ".join(x for x in [main, ov.get("단지", "")] if x)
        k = nx()
        add(f'''{no(k, split2(loc.get("headline", "입지 포인트")))}
<div class="body">{intro}<br>{pts}</div>
<div class="img" style="height:592px;margin-top:34px"><div style="position:absolute;inset:0;background:url(file://{mapf}) 0 -{cy0 * sc:.0f}px/888px auto no-repeat"></div>{marks}<div class="cap" style="color:#555;text-shadow:none;background:rgba(255,255,255,.85);padding:2px 10px;border-radius:6px">지도 © OpenStreetMap · {loc.get("note", "직선거리")}</div></div>''')

    # 물건 -------------------------------------------------------------------
    a = float(area) if area else 0
    size = "소형 평형" if 0 < a <= 60 else "중형 평형" if a <= 85 else "대형 평형"
    t4 = f"전용 {int(a)}㎡,<br>{size}이었다" if a else "어떤<br>물건인가"
    first = hist[0] if hist else None
    hl4 = f'<br><span class="hl">첫 기일은 {md(first[0])}, 감정가 그대로 시작했다.</span>' if first and pct_of(first) == 100 else ""
    lines4 = []
    if area: lines4.append(f"전용 <strong>{area}㎡{', ' + floor if floor else ''}.</strong>{' ' + ov['단지'] + ' 단지.' if ov.get('단지') else ''}")
    if ov.get("감정가"): lines4.append(f"감정가는 <strong>{ov['감정가']} 원.</strong>")
    rows4 = "".join(f'<tr><td style="color:{SUB}">{k}</td><td class="r">{v}</td></tr>' for k, v in p.get("overview", []))
    k = nx()
    add(f'''{no(k, t4)}
<div class="body">{'<br>'.join(lines4)}{hl4}</div>
<table class="tall" style="margin-top:56px;font-size:33px">{rows4}</table>''')

    # 권리 -------------------------------------------------------------------
    clean = str(rt.get("인수 권리", "")).startswith("없음")
    lines5 = []
    if rt.get("말소기준권리"): lines5.append(f"말소기준권리는 <strong>{rt['말소기준권리']}.</strong>")
    if rt.get("임차인"): lines5.append(f"임차인: {rt['임차인']}.")
    if rt.get("특수사항"): lines5.append(f"특수사항: {rt['특수사항']}.")
    if p.get("rights_verdict"): lines5.append(f'<span class="hl">{p["rights_verdict"]}</span>')
    rows5 = "".join(f'<tr><td style="color:{SUB}">{k}</td><td class="r">{v}</td></tr>' for k, v in p.get("rights", []))
    k = nx()
    add(f'''{no(k, "권리는<br>깨끗했다" if clean else "떠안을 권리가<br>있었다")}
<div class="body">{'<br>'.join(lines5)}</div>
<table class="tall" style="margin-top:56px;font-size:33px">{rows5}</table>
{f'<div style="margin-top:26px;font-size:22px;color:#8A817C">매각물건명세서 {p["doc_date"]}</div>' if p.get("doc_date") else ''}''')

    # 유찰 흐름 ----------------------------------------------------------------
    if hist:
        rows6 = ""
        for h in hist:
            pc = pct_of(h) or 0
            col = NAVY if "매각" in h[2] else "#B9AFA8"
            rows6 += f'''<div style="margin-top:62px"><div style="display:flex;justify-content:space-between;font-size:36px"><span style="color:{SUB};font-weight:600">{h[0]}</span><span style="font-weight:800">{h[1].split(" (")[0]} <span style="color:{col}">· {h[2]}</span></span></div>
<div style="height:52px;background:#E7DFD8;border-radius:8px;margin-top:18px"><div style="width:{min(pc, 100)}%;height:100%;background:{col};border-radius:8px;display:flex;align-items:center;justify-content:flex-end;padding-right:16px;color:#fff;font-size:26px;font-weight:800">{pc}%</div></div></div>'''
        amt = last[1].split(" (")[0]
        nth = re.search(r"(\d+)회", last[0])
        who = f"{nb}명이" if nb else "입찰자가"
        if fails:
            t6 = "반값까지<br>떨어졌다" if pct_last is not None and pct_last <= 55 else f"{fails}번<br>유찰됐다"
            b6 = f'{fails}번 유찰되면서 최저가는 감정가의<br><strong>{pct_last}%, {amt} 원</strong>까지 내려왔다.<br><span class="hl">{nth.group(1) + "회차" if nth else "마지막"} 기일, 여기서 {who} 움직였다.</span>'
        else:
            t6 = "첫 기일에<br>바로 팔렸다"
            b6 = f'첫 기일 최저가는 감정가 그대로 <strong>{amt} 원.</strong><br><span class="hl">유찰 없이 {who} 입찰했다.</span>'
        k = nx()
        add(f'''{no(k, t6)}
<div class="body">{b6}</div>
{rows6}''')

    # 낙찰 결과 ----------------------------------------------------------------
    if win:
        t7 = (f"{nb}명이<br>몰렸다" if nb >= 10 else f"{nb}명이<br>경쟁했다" if nb >= 2 else "단독<br>입찰이었다") if nb else "낙찰<br>결과"
        b7 = []
        if lowest and win > lowest:
            b7.append(f"1등은 최저가보다 <strong>{won((win - lowest) * 1e4)} 원</strong>을 더 썼다.")
            b7.append(f"최저가의 {win / lowest * 100:.1f}%다." + (f" 2등은 {r['second']} 원." if r.get("second") else ""))
        elif r.get("second"):
            b7.append(f"2등은 {r['second']} 원.")
        if second and win > second:
            b7.append(f'<span class="hl">1·2등 차이만 {won((win - second) * 1e4)} 원.</span>')
        elif r.get("rate"):
            b7.append(f'<span class="hl">낙찰가는 {r["rate"]}.</span>')
        small = []
        if nb: small.append(f'<div class="card" style="padding:44px 40px"><b style="font-size:84px">{nb}명</b><span style="font-size:28px">응찰자</span></div>')
        if r.get("second"): small.append(f'<div class="card" style="padding:44px 40px"><b style="font-size:84px">{eok(second)}</b><span style="font-size:28px">2순위 · {r["second"]}</span></div>')
        elif appr: small.append(f'<div class="card" style="padding:44px 40px"><b style="font-size:84px">{eok(appr)}</b><span style="font-size:28px">감정가</span></div>')
        k = nx()
        add(f'''{no(k, t7)}
<div class="body">{'<br>'.join(b7)}</div>
<div class="card" style="margin-top:44px;background:{NAVY};border-color:{NAVY};color:#fff;padding:52px 52px">
<span style="color:#BDC5DD;margin:0;font-size:28px">실제 낙찰가{' · ' + md(last[0]) if last else ''}</span><b class="fit" style="font-size:170px;margin-top:10px">{r.get("winning_bid", eok(win))}</b><span style="color:#BDC5DD;font-size:28px">{r.get("rate", "")}</span></div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:22px;margin-top:22px">{''.join(small)}</div>''')

    # 시세 비교 ----------------------------------------------------------------
    if final and win:
        mx = max(x[2] for x in final) or 1
        bars = ""
        for x in final:
            hi = len(x) > 3 and x[3]
            bars += f'''<div style="margin-top:46px"><div style="display:flex;justify-content:space-between;font-size:33px"><span style="font-weight:{800 if hi else 500};color:{NAVY if hi else SUB}">{x[0]}</span><span style="font-weight:800;color:{NAVY if hi else INK}">{x[1]}</span></div>
<div style="height:22px;background:#E7DFD8;border-radius:11px;margin-top:16px"><div style="width:{x[2] / mx * 100:.1f}%;height:100%;background:{NAVY if hi else '#9C938D'};border-radius:11px"></div></div></div>'''
        def rel(base, label):
            d = (win / base - 1) * 100
            a = abs(d)
            amt = "1% 미만" if a < 1 else f"약 {round(a)}%"
            return f"{label}보다 <strong>{amt} {'낮' if d < 0 else '높'}{{}}</strong>", d
        b8, d = [], None
        if avg_row:
            s, d = rel(avg_row[2], "3개월 실거래 평균"); b8.append(s)
        if ask_row:
            s2, _ = rel(ask_row[2], "지금 최저 호가"); b8.append(s2)
        if len(b8) == 2: b8 = [b8[0].format("고") + ",", b8[1].replace(" <strong>", "는 <strong>", 1).format("다") + "."]
        elif b8: b8 = [b8[0].format("다") + "."]
        if avg_row:
            gap = abs(avg_row[2] - win) * 1e4
            b8.append(f'<span class="hl">시세보다 {won(gap)} 원 {"싸게" if win < avg_row[2] else "비싸게"} 샀다.</span>')
            t8 = ("시세 바로 아래에서<br>멈췄다" if -8 < d < -1 else f"시세보다<br>{round(abs(d))}% 싸게 샀다" if d <= -8 else
                  "시세와<br>거의 같았다" if -1 <= d < 3 else f"시세보다<br>{round(d)}% 비싸게 샀다")
        else:
            t8 = "낙찰가 vs<br>지금 시장"
        k = nx()
        add(f'''{no(k, t8)}
<div class="body" style="font-size:31px">{'<br>'.join(b8)}</div>
{bars}
<div style="margin-top:26px;font-size:22px;color:#8A817C">{p.get("final_note", "")} · 실거래 국토부 · 호가 공개 매물</div>''')

    # 지금 팔면 얼마 남나 ----------------------------------------------------------
    if pr:
        gain = net >= 0
        trs = f'<tr><td>매도가 · {pr["basis"]}</td><td class="r">{won(pr["sale"])}</td></tr><tr><td>낙찰가</td><td class="r">− {won(pr["bid"])}</td></tr>'
        trs += "".join(f'<tr><td>{kk}</td><td class="r">− {won(v)}</td></tr>' for kk, v in pr["costs"])
        k = nx()
        add(f'''{no(k, "지금 팔면<br>얼마 남나")}
<div class="body">{pr["basis"]}에 판다고 치면,<br>비용을 다 빼고 <strong>세전 약 {won(net)} 원{'' if gain else ' 손해'}.</strong></div>
<table style="margin-top:30px;font-size:29px">{trs}</table>
<div style="display:flex;justify-content:space-between;align-items:center;margin-top:26px;background:{YEL};border-radius:20px;padding:26px 34px"><span style="font-size:32px;font-weight:800;color:{NAVY}">예상 {'순이익' if gain else '손실'} (세전)</span><span style="font-size:64px;font-weight:800;color:{NAVY}">{'+' if gain else '−'}{won(net)}</span></div>
<div style="margin-top:20px;font-size:21px;color:#8E9AC0;line-height:1.5">1주택·전액 현금 가정 · 양도세·보유 중 이자 제외 · 취득세·중개보수 법정 요율, 인테리어·명도비는 경매해부학 기준 추정</div>''',
            dark=True, foot=False)

    # 한 줄 정리 ----------------------------------------------------------------
    if p.get("quote"):
        q = p["quote"]
    elif nb and nb >= 10 and pct_last is not None and pct_last <= 55:
        q = "반값까지 떨어져도<br>사람이 몰리면<br>가격은 시세로<br>돌아온다."
    elif nb and nb >= 10:
        q = "최저가는 시작일 뿐,<br>낙찰가는<br>경쟁이 정한다."
    elif net is not None and net >= 3e7:
        q = "숫자를 먼저 본 사람이<br>남는 돈을<br>가져간다."
    elif nb is not None and nb <= 3:
        q = "모두가 지나친 물건은<br>조용히<br>팔려 나간다."
    else:
        q = "경매의 답은<br>결국<br>시세표에 있다."
    chain = [f"감정가 {eok(appr)}"] if appr else []
    if fails and lowest: chain += [f"{fails}회 유찰", f"최저 {eok(lowest)}"]
    if nb: chain.append(f"{nb}명 경쟁")
    if win: chain.append(f"{eok(win)} 낙찰")
    add(f'''<div style="margin-top:110px;font-size:30px;font-weight:700;color:{SUB}">경매해부학의 한 줄</div>
<div style="margin-top:34px;font-size:92px;font-weight:800;line-height:1.24;letter-spacing:-0.045em">{q}</div>
<div style="margin-top:40px;font-size:28px;font-weight:700;color:{SUB}">— 경매해부학 · {p["case_no"]}</div>
<div style="position:absolute;left:0;right:0;bottom:0;background:{NAVY};color:#F4EFEA;padding:40px 84px 46px">
<div style="font-size:31px;font-weight:800;line-height:1.5">{' → '.join(chain)}</div>
<div style="margin-top:18px;font-size:22px;color:#AEB8D6;line-height:1.5">⚠ 경매해부학이 낙찰받은 물건이 아닙니다 · 법원 공개 결과·공개 시세 기반 분석이며 법률·투자 자문이 아닙니다</div>
<div style="margin-top:14px;font-size:24px;font-weight:700;color:{YEL}">저장해두고 입찰가 정할 때 다시 보세요 · 해부할 사건번호는 DM으로</div>
</div>''', head=False, foot=False)

    total = len(pages)
    out = {}
    for i, (inner, dark, head, pill, foot) in enumerate(pages, 1):
        h = f'<div class="head">{brand.mono(34)}<span style="margin-left:6px">경매해부학 결과 리포트</span></div>' if head else ""
        pl = f'<div class="pill">{i}/{total}</div>' if pill else ""
        ft = f'<div class="foot"><span>{brand.HANDLE}</span><span>{case}</span></div>' if foot else ""
        out[i] = f'<!doctype html><html lang="ko"><head><meta charset="utf-8">{CSS}</head><body><div class="pg{" dark" if dark else ""}" data-lim="{1262 if foot else 1300}">{h}{pl}{inner}{ft}</div></body></html>'
    return out
