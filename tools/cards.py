#!/usr/bin/env python3
"""경매해부학(인스타 @auction.anatomy) 카드 렌더러.
사용법: python3 tools/cards.py posts/weekNN.json [게시물번호 ...]
posts JSON의 각 게시물을 cards/PNN-1.jpg ~ PNN-6.jpg (1080x1350 JPEG)로 렌더링한다.
필드 설명은 PLAYBOOK.md 참고."""
import json, sys, os, re, html
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brand
BLUE, LIME, INK = brand.NAVY, brand.YELLOW, brand.INK  # 이름은 예전 그대로, 색은 경매해부학 톤
import re as _re
def vis_len(line):
    t = _re.sub(r"<[^>]+>", "", line)
    w = 0
    for ch in t:
        if ch == " ": w += 0.33
        elif ch.isascii(): w += 0.58
        elif ch in "“”‘’·,…": w += 0.5
        else: w += 1.0
    return w
def fit(text, base, width):
    lines = text.split("<br>")
    m = max(vis_len(l) for l in lines)
    return int(min(base, width / (m * 0.97)))

def page(title, bg, color, body, num, foot_right, pill_dark=False, total=6):
    pill = brand.pill(30, dark=pill_dark)
    handle_op = "" if pill_dark else "; opacity: 0.85"
    footer = foot_right if foot_right is not None else ""
    return f'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<title>{title}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link href="https://fonts.googleapis.com/css2?family=Black+Han+Sans&amp;family=Noto+Sans+KR:wght@400;700;900&amp;display=swap" rel="stylesheet">
<style>
body{{margin:0}}
</style>
</helmet>
<div style="position: relative; width: 1080px; height: 1350px; background: {bg}; box-sizing: border-box; padding: 88px 96px; display: flex; flex-direction: column; justify-content: space-between; gap: 44px; font-family: 'Noto Sans KR', sans-serif; word-break: keep-all; color: {color}">
<div style="display: flex; justify-content: space-between; align-items: center">
{pill}
<span style="font-size: 30px; font-weight: 700; text-shadow: 0 0 6px rgba(0,0,0,0.6), 0 2px 12px rgba(0,0,0,0.4)">{num} / {total}</span>
</div>
{body}
{footer}
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":1080,"height":1350}}}}'>
class Component extends DCLogic {{
renderVals() {{
return {{}};
}}
}}
</script>
</body>
</html>
'''

def foot(right, dark=False):
    op = "" if dark else "; opacity: 0.85"
    return f'''<div style="display: flex; justify-content: space-between; align-items: center; font-size: 32px; font-weight: 700">
<span style="{op.strip('; ')}">{brand.HANDLE}</span>
<span>{right}</span>
</div>'''

def cards(n, p):
    out = {}
    out[1] = page(f"게시물 {n} 카드 1 훅", BLUE, "#FFFFFF", f'''<div style="display: flex; flex-direction: column; gap: 40px">
<span style="align-self: flex-start; border: 3px solid #FFFFFF; font-size: 32px; font-weight: 700; padding: 10px 24px; border-radius: 999px">{p["tag"]}</span>
<div style="font-family: 'Black Han Sans', sans-serif; font-size: {fit(p["hook"],116,888)}px; line-height: 1.12; color: {LIME}">{p["hook"]}</div>
<div style="font-family: 'Black Han Sans', sans-serif; font-size: {fit(p["sub"],76,888)}px; line-height: 1.2">{p["sub"]}</div>
</div>''', 1, foot("넘겨서 판결 확인 →"))
    out[2] = page(f"게시물 {n} 카드 2 사건", BLUE, "#FFFFFF", f'''<div style="display: flex; flex-direction: column; gap: 52px">
<div style="font-size: 40px; font-weight: 700; color: {LIME}">사건 개요</div>
<div style="font-family: 'Black Han Sans', sans-serif; font-size: {fit(p["s_title"],96,888)}px; line-height: 1.15">{p["s_title"]}</div>
<div style="background: #FFFFFF; color: {INK}; font-size: 46px; font-weight: 700; line-height: 1.55; padding: 44px 48px; border-radius: 36px">{p["s_body"]}</div>
</div>''', 2, foot("→"))
    out[3] = page(f"게시물 {n} 카드 3 쟁점", INK, "#FFFFFF", f'''<div style="display: flex; flex-direction: column; gap: 48px">
<div style="font-size: 40px; font-weight: 700; color: #C8C8C8">{p["t_intro"]}</div>
<div style="font-family: 'Black Han Sans', sans-serif; font-size: {fit(p["t_big"],100,888)}px; line-height: 1.15; color: {LIME}">{p["t_big"]}</div>
<div style="display: flex; flex-direction: column; gap: 18px">
<span style="font-size: 32px; font-weight: 700; color: #C8C8C8">{p["t_label"]}</span>
<div style="background: {BLUE}; font-size: 42px; font-weight: 700; line-height: 1.55; padding: 40px 44px; border-radius: 36px">{p["t_quote"]}</div>
</div>
</div>''', 3, foot("→"))
    ask = f'\n<div style="font-size: 48px; font-weight: 900">{p["q_ask"]}</div>' if p["q_ask"] else ""
    big = 104 if len(p["opts"]) == 3 else 120
    opt_html = "\n".join(f'''<div style="display: flex; align-items: center; gap: 32px; background: #FFFFFF; border: 5px solid {INK}; border-radius: 32px; padding: {28 if len(p["opts"])==3 else 34}px 40px">
<span style="font-family: 'Black Han Sans', sans-serif; font-size: 80px; line-height: 1; color: {BLUE}">{k}</span>
<span style="font-size: 46px; font-weight: 900; line-height: 1.35">{v}</span>
</div>''' for k, v in p["opts"])
    q_title = p["q_title"].replace(" ", "<br>", 1)
    out[4] = page(f"게시물 {n} 카드 4 퀴즈", LIME, INK, f'''<div style="display: flex; flex-direction: column; gap: 40px">
<div style="font-family: 'Black Han Sans', sans-serif; font-size: {big}px; line-height: 1.1">{q_title}</div>{ask}
<div style="display: flex; flex-direction: column; gap: 22px">
{opt_html}
</div>
<div style="font-size: 40px; font-weight: 700">댓글로 정답 남기고 넘기기!</div>
</div>''', 4, f'''<div style="display: flex; justify-content: space-between; align-items: center; font-size: 32px; font-weight: 700">
<span>{brand.HANDLE}</span>
<span>정답 공개 →</span>
</div>''', pill_dark=True)
    pts = "\n".join(f'<div style="background: #FFFFFF; color: {INK}; border-radius: 28px; padding: 30px 36px; font-size: 40px; font-weight: 700; line-height: 1.45">{x}</div>' for x in p["v_points"])
    pts_block = f'\n<div style="display: flex; flex-direction: column; gap: 20px">\n{pts}\n</div>' if pts else ""
    vfoot = f'\n<div style="font-size: 38px; font-weight: 700; color: {LIME}; line-height: 1.45">{p["v_foot"]}</div>' if p["v_foot"] else ""
    out[5] = page(f"게시물 {n} 카드 5 판결", BLUE, "#FFFFFF", f'''<div style="display: flex; flex-direction: column; gap: 44px">
<div style="font-size: 40px; font-weight: 700">{p["v_title"]}</div>
<div style="display: flex; align-items: center; gap: 36px">
<span style="flex: none; width: 180px; height: 180px; border-radius: 50%; background: {LIME}; color: {BLUE}; font-family: 'Black Han Sans', sans-serif; font-size: 130px; line-height: 180px; text-align: center">{p["v_letter"]}</span>
<span style="font-family: 'Black Han Sans', sans-serif; font-size: {fit(p["v_head"],80,672)}px; line-height: 1.15">{p["v_head"]}</span>
</div>
<div style="font-size: 42px; font-weight: 700; line-height: 1.5">{p["v_exp"]}</div>{pts_block}{vfoot}
</div>''', 5, foot("→"))
    line = f'\n<div style="font-size: 46px; font-weight: 900; line-height: 1.45">{p["l_line"]}</div>' if p["l_line"] else ""
    out[6] = page(f"게시물 {n} 카드 6 교훈", INK, "#FFFFFF", f'''<div style="display: flex; flex-direction: column; gap: 48px">
<div style="font-size: 40px; font-weight: 700; color: #C8C8C8">오늘의 한 줄</div>
<div style="font-family: 'Black Han Sans', sans-serif; font-size: {fit(p["l_big"],92,888)}px; line-height: 1.2">{p["l_big"]}</div>{line}
<div style="display: flex; align-items: center; gap: 24px; background: {BLUE}; border-radius: 32px; padding: 34px 40px">
<svg width="56" height="56" viewBox="0 0 24 24" fill="none" stroke="{LIME}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 3h12v18l-6-4-6 4z"></path></svg>
<span style="font-size: 42px; font-weight: 700; line-height: 1.4">저장해두면 언젠가 써먹는 판례</span>
</div>
</div>''', 6, f'''<div style="display: flex; flex-direction: column; gap: 16px">
<div style="font-size: 26px; color: #C8C8C8; line-height: 1.5">실제 판결 기반 각색 · 법률 자문 아님 · 개별 사안은 전문가 상담<br>출처: {p["src"]}</div>
<span style="font-size: 32px; font-weight: 700; opacity: 0.85">{brand.HANDLE}</span>
</div>''')
    return out



def info_cards(n, p):
    """정보·정책 카드뉴스 6장: 표지 → 핵심 4개 → 3줄 요약."""
    out = {}
    out[1] = page(f"게시물 {n} 정보 1 표지", BLUE, "#FFFFFF", f"""<div style="display: flex; flex-direction: column; gap: 40px">
<span style="align-self: flex-start; background: #FFFFFF; color: {BLUE}; font-size: 32px; font-weight: 900; padding: 12px 26px; border-radius: 999px">{p["tag"]}</span>
<div style="font-family: 'Black Han Sans', sans-serif; font-size: {fit(p["hook"],116,888)}px; line-height: 1.12; color: {LIME}">{p["hook"]}</div>
<div style="font-family: 'Black Han Sans', sans-serif; font-size: {fit(p["sub"],76,888)}px; line-height: 1.2">{p["sub"]}</div>
</div>""", 1, foot("넘겨서 확인 →"))
    looks = [(BLUE, "#FFFFFF", LIME, "#FFFFFF", INK, False), (INK, "#FFFFFF", LIME, BLUE, "#FFFFFF", False),
             (LIME, INK, BLUE, "#FFFFFF", INK, True), (BLUE, "#FFFFFF", LIME, "#FFFFFF", INK, False)]
    for i, it in enumerate(p["items"][:4]):
        bg, fg, num_c, box_bg, box_fg, dark = looks[i]
        tip = f'\n<div style="font-size: 36px; font-weight: 700; line-height: 1.45; opacity: 0.9">💡 {it["tip"]}</div>' if it.get("tip") else ""
        out[i + 2] = page(f"게시물 {n} 정보 {i+2}", bg, fg, f"""<div style="display: flex; flex-direction: column; gap: 44px">
<div style="font-family: 'Black Han Sans', sans-serif; font-size: 120px; line-height: 1; color: {num_c}">0{i+1}</div>
<div style="font-family: 'Black Han Sans', sans-serif; font-size: {fit(it["t"],100,888)}px; line-height: 1.15">{it["t"]}</div>
<div style="background: {box_bg}; color: {box_fg}; font-size: 44px; font-weight: 700; line-height: 1.55; padding: 44px 48px; border-radius: 36px">{it["b"]}</div>{tip}
</div>""", i + 2, f"""<div style="display: flex; justify-content: space-between; align-items: center; font-size: 32px; font-weight: 700">
<span>{brand.HANDLE}</span><span>→</span></div>""", pill_dark=dark)
    rows = "\n".join(f"""<div style="display: flex; align-items: flex-start; gap: 26px; background: #FFFFFF; color: {INK}; border-radius: 30px; padding: 32px 38px">
<span style="flex: none; width: 56px; height: 56px; border-radius: 50%; background: {LIME}; font-family: 'Black Han Sans', sans-serif; font-size: 36px; line-height: 56px; text-align: center">✓</span>
<span style="font-size: 42px; font-weight: 900; line-height: 1.4">{x}</span></div>""" for x in p["sum_points"])
    note = f'\n<div style="font-size: 36px; font-weight: 700; color: {LIME}; line-height: 1.45">{p["sum_note"]}</div>' if p.get("sum_note") else ""
    out[6] = page(f"게시물 {n} 정보 6 요약", INK, "#FFFFFF", f"""<div style="display: flex; flex-direction: column; gap: 40px">
<div style="font-family: 'Black Han Sans', sans-serif; font-size: 96px; line-height: 1.15">저장 각!<br><span style="color: {LIME}">3줄 요약</span></div>
<div style="display: flex; flex-direction: column; gap: 20px">
{rows}
</div>{note}
</div>""", 6, f"""<div style="display: flex; flex-direction: column; gap: 16px">
<div style="font-size: 26px; color: #C8C8C8; line-height: 1.5">{p.get("asof", "")} · 일반 정보이며 개별 상황은 전문가 확인<br>출처: {p["src"]}</div>
<span style="font-size: 32px; font-weight: 700; opacity: 0.85">{brand.HANDLE}</span>
</div>""")
    return out


def cover_photo(path, W=1080, H=1350):
    """표지 사진이 작으면(세로 < 1350) 꽉 채우려 3배 넘게 늘리지 않는다(2026-12-21 사용자 지적: 1장 사진이 너무 깨짐).
    원래 비율 그대로 가로 1080에 맞춰 위쪽에 선명하게 두고, 아래는 같은 사진을 흐리게 채워 이어 붙인다.
    합성 결과는 /tmp 에만 만든다(저장소에 파일을 남기지 않음)."""
    from PIL import Image, ImageFilter, ImageEnhance
    im = Image.open(path).convert("RGB"); w, h = im.size
    if h >= H and w >= W:
        return path
    s = max(W / w, H / h)
    back = im.resize((round(w * s), round(h * s)), Image.LANCZOS)
    l, t = (back.width - W) // 2, (back.height - H) // 2
    back = ImageEnhance.Brightness(back.crop((l, t, l + W, t + H)).filter(ImageFilter.GaussianBlur(28))).enhance(0.7)
    fh = min(round(h * W / w), H)
    fg = im.resize((W, round(h * W / w)), Image.LANCZOS).crop((0, 0, W, fh)).filter(ImageFilter.UnsharpMask(2, 60, 2))
    fade = min(160, fh // 4)
    mask = Image.linear_gradient("L").rotate(180).resize((W, fade))  # 255(위) → 0(아래)
    full = Image.new("L", (W, fh), 255); full.paste(mask, (0, fh - fade))
    back.paste(fg, (0, 0), full)
    out = os.path.join("/tmp", "cover_" + os.path.basename(path))
    back.save(out, quality=94)
    return out

def auction_cards(n, p):
    """추천 경매 매물: 표지 → 입지 포인트(지도) → 물건 개요 → 권리분석 → 시세 → 예상 입찰가 → 체크리스트·경고 → 팔로우 안내."""
    from emoji import emoji_html
    def rows(items, light=True):
        bg, fg = ("#FFFFFF", INK) if light else ("rgba(255,255,255,0.12)", "#FFFFFF")
        return "\n".join(f"""<div style="display: flex; justify-content: space-between; align-items: center; gap: 24px; background: {bg}; color: {fg}; border-radius: 26px; padding: 26px 34px">
<span style="font-size: 36px; font-weight: 700; opacity: 0.75; flex: none">{k}</span>
<span style="font-size: 40px; font-weight: 900; text-align: right">{v}</span></div>""" for k, v in items)
    arrow = f"""<div style="display: flex; justify-content: space-between; font-size: 32px; font-weight: 700"><span>{brand.HANDLE}</span><span>→</span></div>"""
    pages = []  # (title, bg, color, body, foot, pill_dark)
    cover_bg, credit = BLUE, ""
    if p.get("bg_image"):  # 법원경매정보 현황조사서 전경 사진 (사람·차량번호·호수 안 보이는 것)
        cover_bg = (f"linear-gradient(180deg, rgba(11,15,26,0.12) 0%, rgba(11,15,26,0.38) 38%, rgba(26,43,94,0.88) 72%, rgba(26,43,94,0.97) 100%), "
                    f"url('file://{cover_photo(os.path.join(ROOT, p['bg_image']))}') center/cover no-repeat")
        credit = f'<div style="font-size: 24px; opacity: 0.75">사진: {p.get("bg_credit", "법원경매정보 현황조사서")}</div>'
    pages.append(("표지", cover_bg, "#FFFFFF", f"""<div style="display: flex; flex-direction: column; gap: 34px; margin-top: auto">
<span style="align-self: flex-start; background: {LIME}; color: {INK}; font-size: 34px; font-weight: 900; padding: 12px 28px; border-radius: 999px">추천 경매 매물</span>
<div style="font-size: 44px; font-weight: 900; opacity: 0.9">{p["case_no"]}</div>
<div style="font-family: 'Black Han Sans', sans-serif; font-size: {fit(p["hook"],108,888)}px; line-height: 1.12; color: {LIME}">{p["hook"]}</div>
{p.get("cover_extra", "")}
<div style="font-size: 46px; font-weight: 700; line-height: 1.45">{p["sub"]}</div>
{credit}
</div>""", foot("넘겨서 분석 보기 →"), False))
    loc = p.get("location")
    if loc:  # 입지 포인트: 배경 지도(OpenStreetMap) + 핀 + 강점 3개
        bg = (f"linear-gradient(180deg, rgba(255,255,255,0.10) 0%, rgba(255,255,255,0) 30%, rgba(11,15,26,0) 50%, rgba(11,15,26,0.88) 62%, rgba(11,15,26,1) 82%), "
              f"url('file://{ROOT}/{loc['map_image']}') 0px {-loc.get('shift', 0)}px / 1080px 1350px no-repeat, {INK}")
        pins = ""
        for pin in loc.get("pins", []):
            main = pin.get("main")
            col, fg = (BLUE, "#FFFFFF") if main else ("#FFFFFF", INK)
            pins += f"""<div style="position: absolute; left: {pin['x']}px; top: {pin['y'] - loc.get('shift', 0)}px; transform: translate(-50%, -100%); display: flex; flex-direction: column; align-items: center">
<div style="display: flex; align-items: center; gap: 10px; background: {col}; color: {fg}; font-size: {40 if main else 32}px; font-weight: 900; padding: {'16px 26px' if main else '10px 20px'}; border-radius: 999px; border: 4px solid {INK}; box-shadow: 0 10px 24px rgba(0,0,0,.25); white-space: nowrap">{emoji_html(pin.get('e','📍'), 52 if main else 40)}{pin['label']}</div>
<div style="width: 0; height: 0; border-left: 16px solid transparent; border-right: 16px solid transparent; border-top: 22px solid {INK}"></div></div>"""
        pts = "\n".join(f"""<div style="display: flex; gap: 22px; align-items: center">{emoji_html(e, 70)}
<div style="display: flex; flex-direction: column; gap: 4px"><span style="font-size: 40px; font-weight: 900">{t}</span><span style="font-size: 30px; font-weight: 700; color: #D6D6D6">{d}</span></div></div>""" for e, t, d in loc["points"])
        pages.append(("입지", bg, "#FFFFFF", f"""{pins}
<div style="position: absolute; left: 96px; top: 196px; display: flex; flex-direction: column; align-items: flex-start; gap: 10px">
<span style="color: {INK}; font-size: 30px; font-weight: 900; letter-spacing: 1px; text-shadow: 0 0 3px #FFFFFF, 0 0 8px #FFFFFF, 0 0 14px rgba(255,255,255,0.9)">입지 포인트</span>
<div style="font-family: 'Black Han Sans', sans-serif; font-size: {fit(loc['headline'],78,860)}px; line-height: 1.15; color: {INK}; background: {LIME}; padding: 10px 26px; border-radius: 18px; border: 5px solid {INK}">{loc['headline']}</div></div>
<div style="display: flex; flex-direction: column; gap: 26px; margin-top: auto">
{pts}
</div>""", f"""<div style="display: flex; justify-content: space-between; align-items: center; font-size: 24px; color: #BDBDBD"><span>{loc.get('note','거리는 단지 기준 직선거리')} · 지도 © OpenStreetMap</span><span style="font-size: 32px; font-weight: 700; color: #FFFFFF">→</span></div>""", False))
    pages.append(("개요", "#FFFFFF", INK, f"""<div style="display: flex; flex-direction: column; gap: 22px">
<div style="font-family: 'Black Han Sans', sans-serif; font-size: 84px; line-height: 1.1">물건 개요</div>
{rows(p["overview"])}
</div>""", arrow, True))
    risk = p.get("rights_verdict", "")
    pages.append(("권리", INK, "#FFFFFF", f"""<div style="display: flex; flex-direction: column; gap: 22px">
<div style="font-family: 'Black Han Sans', sans-serif; font-size: 84px; line-height: 1.1">권리분석</div>
{rows(p["rights"], light=False)}
<div style="background: {LIME}; color: {INK}; border-radius: 26px; padding: 28px 34px; font-size: 42px; font-weight: 900; line-height: 1.4">{risk}</div>
</div>""", f"""<div style="display: flex; flex-direction: column; gap: 12px"><div style="font-size: 26px; color: #C8C8C8">매각물건명세서·현황조사서 기준 ({p.get("doc_date","")}) · 원문 확인 필수</div>
<span style="font-size: 32px; font-weight: 700; opacity: 0.85">{brand.HANDLE}</span></div>""", False))
    pages.append(("시세", LIME, INK, f"""<div style="display: flex; flex-direction: column; gap: 22px">
<div style="font-family: 'Black Han Sans', sans-serif; font-size: 84px; line-height: 1.1">시세 비교</div>
{rows(p["market"])}
<div style="font-size: 36px; font-weight: 700; line-height: 1.45">{p.get("market_note","")}</div>
</div>""", arrow, True))
    pages.append(("입찰가", BLUE, "#FFFFFF", f"""<div style="display: flex; flex-direction: column; gap: 30px">
<div style="font-size: 42px; font-weight: 700">경매해부학 예상 입찰가</div>
<div style="font-family: 'Black Han Sans', sans-serif; font-size: {fit(p["bid"],120,888)}px; line-height: 1.1; color: {LIME}">{p["bid"]}</div>
<div style="font-size: 40px; font-weight: 700; line-height: 1.5">{p["bid_basis"]}</div>
{rows(p.get("bid_rows", []))}
</div>""", foot("→"), False))
    checks = "\n".join(f"""<div style="display: flex; gap: 22px; align-items: flex-start; font-size: 40px; font-weight: 700; line-height: 1.4"><span style="color: {LIME}">✓</span><span>{c}</span></div>""" for c in p["checklist"])
    pages.append(("체크", INK, "#FFFFFF", f"""<div style="display: flex; flex-direction: column; gap: 30px">
<div style="font-family: 'Black Han Sans', sans-serif; font-size: 84px; line-height: 1.1">입찰 전 체크</div>
<div style="display: flex; flex-direction: column; gap: 18px">{checks}</div>
<div style="border: 4px solid #FF5A5A; border-radius: 26px; padding: 26px 32px; font-size: 34px; font-weight: 700; line-height: 1.5; color: #FFD0D0">⚠ 투자 판단과 책임은 본인에게 있습니다. 공개 자료를 바탕으로 한 개인 분석이며 법률·투자 자문이 아닙니다. 입찰 전 등기부등본·매각물건명세서 원문과 현장을 반드시 직접 확인하세요.</div>
</div>""", f"""<div style="display: flex; flex-direction: column; gap: 12px"><div style="font-size: 26px; color: #C8C8C8">출처: {p["src"]}</div>
<span style="font-size: 32px; font-weight: 700; opacity: 0.85">{brand.HANDLE}</span></div>""", False))
    pages.append(("팔로우", BLUE, "#FFFFFF", f"""<div style="display: flex; flex-direction: column; gap: 44px; align-items: flex-start">
<div style="display: flex; gap: 18px">{emoji_html("🏠", 150)}{emoji_html("🔔", 150)}</div>
<div style="font-family: 'Black Han Sans', sans-serif; font-size: 96px; line-height: 1.15">계속해서<br><span style="color: {LIME}">매력적인 경매 매물</span>을<br>받아보고 싶으면</div>
<div style="background: {LIME}; color: {INK}; font-family: 'Black Han Sans', sans-serif; font-size: 80px; padding: 14px 44px; border-radius: 999px; border: 6px solid {INK}">팔로우! 부탁드려요</div>
<div style="display: flex; align-items: center; gap: 20px; font-size: 42px; font-weight: 700; line-height: 1.5">{emoji_html("💬", 72)}<span>궁금하신 사항 있으면<br>DM 혹은 댓글 부탁드립니다</span></div>
</div>""", f"""<div style="display: flex; justify-content: space-between; align-items: center; font-size: 36px; font-weight: 900"><span>{brand.HANDLE}</span><span style="opacity: 0.85">{brand.NAME}</span></div>""", False))
    total = len(pages)
    return {i: page(f"경매 {n} {i} {t}", bg, col, body, i, ft, pill_dark=pd, total=total)
            for i, (t, bg, col, body, ft, pd) in enumerate(pages, 1)}

def won_txt(v):
    """원 → '3억 9,418만' (만 원 단위 반올림)."""
    m = round(abs(v) / 10000)
    e, r = divmod(m, 10000)
    s = (f"{e}억" if e else "") + (f" {r:,}만" if r else "")
    return s.strip() or "0"

def eok_txt(v):
    """원 → '3.9억' (1억 미만은 '7,200만')."""
    return f"{abs(v) / 1e8:.1f}억" if abs(v) >= 1e8 else f"{round(abs(v) / 10000):,}만"

def profit_calc(pf, year=None):
    """경매 결과 카드의 '팔면 남는 돈'(2026-12-21 사용자 요청). 숫자는 모두 여기서 계산한다(손계산 금지).
    pf: winning_bid(원), sale_price(원, 같은 면적 3개월 실거래 평균), area(전용㎡), built(준공 연도),
        occupancy('소유자'|'임차인_배당'|'임차인_미배당'|'공실'), [repair, eviction 원 — 직접 지정 시]
    가정: 1주택·전액 현금 매입, 양도세·보유 중 이자 제외(세전)."""
    import datetime
    year = year or datetime.date.today().year
    bid, sale, area = pf["winning_bid"], pf["sale_price"], float(pf["area"])
    # 취득세(주택 유상취득·1주택): 6억 이하 1%, 6~9억 구간 비례, 9억 초과 3% + 지방교육세(취득세율의 1/10) + 농특세(85㎡ 초과 0.2%)
    if bid <= 6e8: t = 1.0
    elif bid <= 9e8: t = bid / 1e8 * 2 / 3 - 3
    else: t = 3.0
    acq_rate = t + t / 10 + (0.2 if area > 85 else 0)
    acq = bid * acq_rate / 100
    # 매도 중개보수 상한요율(2021.10~): 5천 미만 0.6%(한도 25만), 2억 미만 0.5%(한도 80만), 9억 미만 0.4%, 12억 미만 0.5%, 15억 미만 0.6%, 그 이상 0.7%
    if sale < 5e7: br_rate, cap = 0.6, 250000
    elif sale < 2e8: br_rate, cap = 0.5, 800000
    elif sale < 9e8: br_rate, cap = 0.4, None
    elif sale < 12e8: br_rate, cap = 0.5, None
    elif sale < 15e8: br_rate, cap = 0.6, None
    else: br_rate, cap = 0.7, None
    broker = sale * br_rate / 100
    if cap: broker = min(broker, cap)
    # 인테리어(수리비): 연식 25년 이상 700만, 15~24년 500만, 15년 미만 300만 (auction-case-analysis 기본값), 84㎡ 넘으면 면적 비례
    age = year - int(pf.get("built") or year)
    base = 700e4 if age >= 25 else 500e4 if age >= 15 else 300e4
    repair = pf.get("repair", round(base * max(1.0, area / 84.9), -4))
    occ = pf.get("occupancy", "소유자")
    ev_default = {"소유자": 300e4, "임차인_배당": 100e4, "임차인_미배당": 500e4, "공실": 0}
    eviction = pf.get("eviction", ev_default.get(occ, 500e4))
    occ_txt = {"소유자": "소유자 점유", "임차인_배당": "배당받는 임차인", "임차인_미배당": "배당 못 받는 임차인", "공실": "공실"}.get(occ, occ)
    etc = 160e4  # 법무·등기 60만 + 기타 100만
    costs = [
        (f"취득세 등 ({acq_rate:.1f}%)", acq),
        (f"매도 중개보수 ({br_rate:g}%)", broker),
        ("인테리어", repair),
        (f"명도비 ({occ_txt})", eviction),
        ("법무·기타", etc),
    ]
    net = sale - bid - sum(v for _, v in costs)
    return {"sale": sale, "bid": bid, "costs": costs, "net": net, "basis": pf.get("sale_basis", "3개월 실거래 평균")}

def profit_input(p):
    """profit 필드가 없으면 카드 JSON의 기존 값에서 뽑는다(맥 작업 형식을 바꾸지 않아도 되게).
    낙찰가 = final 의 강조(true) 막대(만원), 매도가 = final 의 '3개월 실거래' 막대(만원),
    면적 = overview '면적'의 '전용 ○㎡', 준공 = overview '단지'의 '○○○○년', 점유 = rights '임차인' 문구.
    하나라도 못 찾으면 None(순이익 표시 없이 렌더)."""
    if p.get("profit"):
        return dict(p["profit"])
    fin = p.get("final") or []
    bid = next((r[2] for r in fin if len(r) > 3 and r[3]), None)
    sale_row = next((r for r in fin if str(r[0]).startswith("3개월 실거래")), None)
    ov = {k: v for k, v in (p.get("overview") or [])}
    rt = {k: v for k, v in (p.get("rights") or [])}
    area = re.search(r"([\d.]+)\s*㎡", ov.get("면적", "") or p.get("sub", ""))
    built = re.search(r"((?:19|20)\d\d)년", ov.get("단지", "") + " " + ov.get("준공", "") + " " + ov.get("연식", ""))
    if not (bid and sale_row and area):
        return None
    t = rt.get("임차인", "")
    if "공실" in t: occ = "공실"
    elif "소유자" in t or "채무자" in t: occ = "소유자"
    elif "배당" in t and not any(x in t for x in ("미배당", "못", "없음", "안 함", "안함")): occ = "임차인_배당"
    else: occ = "임차인_미배당"  # 애매하면 명도비를 크게 잡는다
    m = re.search(r"(\d+)\s*건", str(sale_row[0]))
    basis = "3개월 실거래 " + ((m.group(1) + "건" + ("" if m.group(1) == "1" else " 평균")) if m else "평균")
    return {"winning_bid": int(bid) * 10000, "sale_price": int(sale_row[2]) * 10000, "sale_basis": basis,
            "area": float(area.group(1)), "built": int(built.group(1)) if built else None, "occupancy": occ}

def result_cards(n, p):
    """경매 결과 해부(2026-12-17~, 매일 12:30): 표지 → 입지(지도) → 물건 개요 → 권리분석 → 경매 진행·결과 → 최종 분석(낙찰가 vs 3개월 실거래 vs 호가) → 해부 포인트·경고 → 팔로우.
    p: case_no, hook, sub, bg_image?, location?, overview, rights, rights_verdict, doc_date, history[[회차·날짜, 최저가, 결과]],
       result{winning_bid, rate, bidders, second, note}, final[[이름, 값 글자, 금액(만원 숫자), 강조?]], final_note, final_verdict, takeaways[], src"""
    from emoji import emoji_html
    pi = profit_input(p)
    pr = profit_calc(pi) if pi else None
    cover_extra = ""
    if pr:
        gain = pr["net"] >= 0
        cover_extra = f"""<div style="align-self: flex-start; display: flex; align-items: center; gap: 22px; background: {'#FFFFFF' if gain else '#FF5A5A'}; color: {INK if gain else '#FFFFFF'}; border-radius: 24px; padding: 14px 30px">
<span style="font-size: 34px; font-weight: 900; line-height: 1.25">{'팔면 남는 돈' if gain else '팔면 손해'}<br><span style="font-size: 24px; font-weight: 700; opacity: 0.7">3개월 실거래가 매도 · 비용 차감 · 세전</span></span>
<span style="font-family: 'Black Han Sans', sans-serif; font-size: 76px; line-height: 1; color: {'#E5484D' if gain else '#FFFFFF'}">{'+' if gain else '−'}{eok_txt(pr['net'])}</span></div>"""
    base = auction_cards(n, dict(p, bid="-", bid_basis="", bid_rows=[], market=[], checklist=[], src=p.get("src", ""), hook=p["hook"], cover_extra=cover_extra))
    # auction_cards 의 표지·입지·개요·권리 장을 그대로 쓰고(배지 문구만 바꿈) 뒤쪽을 결과용으로 새로 만든다
    keep = 4 if p.get("location") else 3
    pages = [base[i] for i in range(1, keep + 1)]
    pages[0] = pages[0].replace(">추천 경매 매물</span>", ">경매 결과 해부</span>")
    def rows(items, light=True):
        bg, fg = ("#FFFFFF", INK) if light else ("rgba(255,255,255,0.12)", "#FFFFFF")
        return "\n".join(f"""<div style="display: flex; justify-content: space-between; align-items: center; gap: 24px; background: {bg}; color: {fg}; border-radius: 22px; padding: 16px 34px">
<span style="font-size: 34px; font-weight: 700; opacity: 0.75; flex: none">{k}</span>
<span style="font-size: 38px; font-weight: 900; text-align: right">{v}</span></div>""" for k, v in items)
    r = p["result"]
    hist = "\n".join(f"""<div style="display: flex; justify-content: space-between; align-items: center; gap: 18px; font-size: 34px; font-weight: 700; padding: 10px 0; border-bottom: 2px solid rgba(255,255,255,0.18)">
<span style="opacity: 0.8; flex: none">{a}</span><span style="font-weight: 900">{b}</span><span style="flex: none; background: {'#FF5A5A' if '유찰' in c else LIME}; color: {'#FFFFFF' if '유찰' in c else INK}; font-size: 28px; font-weight: 900; padding: 6px 18px; border-radius: 999px">{c}</span></div>""" for a, b, c in p["history"])
    res_rows = [["낙찰가율", r["rate"]], ["응찰자", r["bidders"]]] + ([["2순위", r["second"]]] if r.get("second") else [])
    tail = []
    tail.append(("결과", BLUE, "#FFFFFF", f"""<div style="display: flex; flex-direction: column; gap: 20px">
<div style="font-family: 'Black Han Sans', sans-serif; font-size: 80px; line-height: 1.1">경매 진행·결과</div>
<div style="display: flex; flex-direction: column">{hist}</div>
<div style="background: {LIME}; color: {INK}; border-radius: 30px; padding: 20px 34px; display: flex; justify-content: space-between; align-items: center; gap: 20px">
<span style="font-size: 34px; font-weight: 900; flex: none">실제 낙찰가</span>
<span style="font-family: 'Black Han Sans', sans-serif; font-size: {fit(r['winning_bid'],88,560)}px; line-height: 1.1">{r['winning_bid']}</span></div>
<div style="display: flex; flex-direction: column; gap: 14px">{rows(res_rows, light=False)}</div>
<div style="font-size: 30px; font-weight: 700; opacity: 0.85; line-height: 1.45">{r.get('note','')}</div>
</div>""", foot("→"), False))
    mx = max(v for _, _, v, *_ in p["final"]) or 1
    bars = "\n".join(f"""<div style="display: flex; flex-direction: column; gap: 8px">
<div style="display: flex; justify-content: space-between; font-size: 32px; font-weight: {900 if (h[0] if h else False) else 700}"><span>{lab}</span><span>{txt}</span></div>
<div style="height: 32px; border-radius: 12px; background: rgba(255,255,255,0.10)"><div style="height: 100%; width: {max(8, round(v / mx * 100))}%; border-radius: 14px; background: {LIME if (h[0] if h else False) else 'rgba(255,255,255,0.55)'}"></div></div></div>""" for lab, txt, v, *h in p["final"])
    tail.append(("최종", INK, "#FFFFFF", f"""<div style="display: flex; flex-direction: column; gap: 22px">
<div style="display: flex; flex-direction: column; gap: 8px">
<div style="font-size: 32px; font-weight: 900; color: {brand.YELLOW}; letter-spacing: 1px">최종 분석 <span style="color: #FFFFFF; opacity: 0.6; font-weight: 700; letter-spacing: 0">· {p.get('final_note','')}</span></div>
<div style="font-family: 'Black Han Sans', sans-serif; font-size: 76px; line-height: 1.12">낙찰가 vs 지금 시장</div></div>
{bars}
<div style="background: {LIME}; color: {INK}; border-radius: 26px; padding: 24px 32px; font-size: 34px; font-weight: 900; line-height: 1.42">{p['final_verdict']}</div>
</div>""", f"""<div style="display: flex; flex-direction: column; gap: 12px"><div style="font-size: 26px; color: #C8C8C8">실거래 국토부 · 호가 공개 매물 기준 · 세금·비용 전</div>
<span style="font-size: 32px; font-weight: 700; opacity: 0.85">{brand.HANDLE}</span></div>""", False))
    if pr:
        def prow(lab, v, sign, strong=False):
            return f"""<div style="display: flex; justify-content: space-between; align-items: center; gap: 20px; padding: 13px 0; border-bottom: 2px solid rgba(255,255,255,0.14); font-size: {36 if strong else 33}px; font-weight: {900 if strong else 700}">
<span style="opacity: {1 if strong else 0.85}">{lab}</span><span style="font-weight: 900; flex: none">{sign}{won_txt(v)}</span></div>"""
        lines = prow(f"매도가 · {pr['basis']}", pr["sale"], "", True) + prow("낙찰가", pr["bid"], "− ") + "".join(prow(l, v, "− ") for l, v in pr["costs"])
        gain = pr["net"] >= 0
        tail.append(("순이익", INK, "#FFFFFF", f"""<div style="display: flex; flex-direction: column; gap: 22px">
<div style="display: flex; flex-direction: column; gap: 8px">
<div style="font-size: 32px; font-weight: 900; color: {brand.YELLOW}; letter-spacing: 1px">결론</div>
<div style="font-family: 'Black Han Sans', sans-serif; font-size: 76px; line-height: 1.12">지금 팔면 얼마 남나</div></div>
<div style="display: flex; flex-direction: column">{lines}</div>
<div style="background: {LIME if gain else '#FF5A5A'}; color: {INK if gain else '#FFFFFF'}; border-radius: 30px; padding: 22px 34px; display: flex; justify-content: space-between; align-items: center; gap: 20px">
<span style="font-size: 36px; font-weight: 900; flex: none">{'예상 순이익' if gain else '예상 손실'}<br><span style="font-size: 24px; font-weight: 700; opacity: 0.7">세전</span></span>
<span style="font-family: 'Black Han Sans', sans-serif; font-size: {fit(won_txt(pr['net']), 84, 560)}px; line-height: 1.1">{'' if gain else '−'}{won_txt(pr['net'])}</span></div>
</div>""", f"""<div style="display: flex; flex-direction: column; gap: 12px"><div style="font-size: 25px; color: #C8C8C8; line-height: 1.45">1주택·전액 현금 매입 가정 · 양도세·보유 중 이자 제외(세전) · 취득세·중개보수는 법정 요율, 인테리어·명도비는 경매해부학 기준 추정</div>
<span style="font-size: 32px; font-weight: 700; opacity: 0.85">{brand.HANDLE}</span></div>""", False))
    tk = "\n".join(f"""<div style="display: flex; gap: 22px; align-items: flex-start; font-size: 40px; font-weight: 700; line-height: 1.4"><span style="color: {LIME}">{i}</span><span>{t}</span></div>""" for i, t in enumerate(p["takeaways"], 1))
    tail.append(("포인트", INK, "#FFFFFF", f"""<div style="display: flex; flex-direction: column; gap: 30px">
<div style="font-family: 'Black Han Sans', sans-serif; font-size: 84px; line-height: 1.1">해부 포인트</div>
<div style="display: flex; flex-direction: column; gap: 20px">{tk}</div>
<div style="border: 4px solid #FF5A5A; border-radius: 26px; padding: 24px 30px; font-size: 32px; font-weight: 700; line-height: 1.5; color: #FFD0D0">⚠ 경매해부학이 낙찰받은 물건이 아닙니다. 법원 공개 결과와 공개 시세로 만든 분석이며 법률·투자 자문이 아닙니다. 투자 판단과 책임은 본인에게 있습니다.</div>
</div>""", f"""<div style="display: flex; flex-direction: column; gap: 12px"><div style="font-size: 26px; color: #C8C8C8">출처: {p["src"]}</div>
<span style="font-size: 32px; font-weight: 700; opacity: 0.85">{brand.HANDLE}</span></div>""", False))
    tail.append(("팔로우", BLUE, "#FFFFFF", f"""<div style="display: flex; flex-direction: column; gap: 44px; align-items: flex-start">
<div style="display: flex; gap: 18px">{emoji_html("🔨", 150)}{emoji_html("🔍", 150)}</div>
<div style="font-family: 'Black Han Sans', sans-serif; font-size: 96px; line-height: 1.15">매일 하나씩<br><span style="color: {LIME}">실제 낙찰 결과</span>를<br>해부합니다</div>
<div style="background: {LIME}; color: {INK}; font-family: 'Black Han Sans', sans-serif; font-size: 80px; padding: 14px 44px; border-radius: 999px; border: 6px solid {INK}">팔로우! 부탁드려요</div>
<div style="display: flex; align-items: center; gap: 20px; font-size: 42px; font-weight: 700; line-height: 1.5">{emoji_html("💬", 72)}<span>해부해 보고 싶은 사건번호를<br>DM·댓글로 보내 주세요</span></div>
</div>""", f"""<div style="display: flex; justify-content: space-between; align-items: center; font-size: 36px; font-weight: 900"><span>{brand.HANDLE}</span><span style="opacity: 0.85">{brand.NAME}</span></div>""", False))
    total = len(pages) + len(tail)
    # 앞 장들의 쪽 번호(n/total)를 새 총 장수로 다시 맞춘다
    import re as _re
    pages = [_re.sub(r"(\d+) / \d+<", lambda m: f"{m.group(1)} / {total}<", pg, count=1) for pg in pages]
    out = {i: pg for i, pg in enumerate(pages, 1)}
    for j, (t, bg, col, body, ft, pd) in enumerate(tail, len(pages) + 1):
        out[j] = page(f"결과 {n} {j} {t}", bg, col, body, j, ft, pill_dark=pd, total=total)
    return out

FONT_CSS = """<style>
@font-face{font-family:'Black Han Sans';src:url('file://%(r)s/fonts/BlackHanSans-Regular.ttf')}
@font-face{font-family:'Noto Sans KR';src:url('file://%(r)s/fonts/NotoSansKR[wght].ttf');font-weight:100 900}
body{margin:0}</style>""" % {"r": ROOT}

def plain(s):
    inner = re.search(r"<x-dc>(.*)</x-dc>", s, re.S).group(1)
    inner = re.sub(r"<helmet>.*?</helmet>", "", inner, flags=re.S)
    return '<!doctype html><html lang="ko"><head><meta charset="utf-8">' + FONT_CSS + '</head><body>' + inner + '</body></html>'

def main():
    data = json.load(open(sys.argv[1]))
    only = {int(x) for x in sys.argv[2:]}
    from playwright.sync_api import sync_playwright
    out_dir = os.path.join(ROOT, "cards"); os.makedirs(out_dir, exist_ok=True)
    problems = []
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox", "--allow-file-access-from-files"])
        pg = br.new_page(viewport={"width": 1080, "height": 1350})
        for post in data["posts"]:
            n = int(post["id"])
            if only and n not in only: continue
            maker = {"info": info_cards, "auction": auction_cards, "auction_result": result_cards}.get(post.get("type"), cards)
            if post.get("type") in ("reel", "short") and not post.get("also_cards"): continue
            if post.get("type") == "auction_result" and post.get("style") != "classic":
                # 2026-12-24 사용자 확정: 결과 카드는 매거진 스타일(tools/result_mag.py)
                import result_mag
                for k, s in result_mag.cards(n, post, profit_input, profit_calc).items():
                    tmp = os.path.join("/tmp", f"X{n}-{k}.html")
                    open(tmp, "w").write(s)
                    pg.goto("file://" + tmp)
                    pg.evaluate("document.fonts.ready")
                    pg.wait_for_timeout(300)
                    pg.evaluate(result_mag.FIT_JS)
                    fonts_ok = pg.evaluate("document.fonts.check(\"40px 'Pretendard'\")")
                    bottom, right = pg.evaluate(result_mag.CHECK_JS)
                    path = os.path.join(out_dir, f"{post.get('prefix', 'R')}{n:02d}-{k}.jpg")
                    pg.screenshot(path=path, type="jpeg", quality=90, clip={"x": 0, "y": 0, "width": 1080, "height": 1350})
                    os.remove(tmp)
                    if bottom > 1262 or right > 1000: problems.append(f"OVERFLOW R{n:02d}-{k} 아래 {bottom} 오른쪽 {right}")
                    if not fonts_ok: problems.append(f"FONT R{n:02d}-{k}")
                    print("rendered", path)
                continue
            for k, s in maker(n, post).items():
                tmp = os.path.join("/tmp", f"X{n}-{k}.html")
                open(tmp, "w").write(plain(s))
                pg.goto("file://" + tmp)
                pg.evaluate("document.fonts.ready")
                pg.wait_for_timeout(200)
                fonts_ok = pg.evaluate("document.fonts.check(\"40px 'Black Han Sans'\") && document.fonts.check(\"40px 'Noto Sans KR'\")")
                ov = pg.evaluate("(()=>{const r=document.body.firstElementChild; const c=[...r.children].filter(e=>getComputedStyle(e).position!=='absolute').map(e=>e.getBoundingClientRect()); let g=999; for(let i=1;i<c.length;i++) g=Math.min(g, c[i].top-c[i-1].bottom); return [r.scrollWidth, r.scrollHeight, Math.round(g)]})()")
                path = os.path.join(out_dir, f"{post.get('prefix', 'P')}{n:02d}-{k}.jpg")
                pg.screenshot(path=path, type="jpeg", quality=90, clip={"x": 0, "y": 0, "width": 1080, "height": 1350})
                if ov[0] > 1080 or ov[1] > 1350: problems.append(f"OVERFLOW P{n:02d}-{k} {ov}")
                if ov[2] < 40: problems.append(f"TIGHT P{n:02d}-{k} 머리글·본문·바닥글 간격 {ov[2]}px")
                if not fonts_ok: problems.append(f"FONT P{n:02d}-{k}")
                print("rendered", path)
        br.close()
    for x in problems: print(x)
    sys.exit(1 if problems else 0)

if __name__ == "__main__":
    main()
