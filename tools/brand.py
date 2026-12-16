"""경매해부학 브랜드 공통값 (2026-12-16 인스타 @real.estate_kr '부동산 썰방' → @auction.anatomy '경매해부학' 통일).
색: 남색 · 노랑 · 흰색 (유튜브 로고 youtube/design/logo.html #L3 '해' 모노그램 톤).
cards.py · reels.py · shorts.py · clean.py · slides.py 가 여기서 이름·핸들·색을 가져간다."""

NAME = "경매해부학"
HANDLE = "@auction.anatomy"
HASHTAG = "#경매해부학"

NAVY = "#1A2B5E"    # 예전 BLUE(#2E4BFF) 자리: 표지·강조 배경
YELLOW = "#FFC83D"  # 예전 LIME(#E3FF5C) 자리: 포인트·알약
INK = "#0B0F1A"     # 예전 INK(#111111) 자리: 어두운 배경·글자


def mono(px=40, ring=YELLOW):
    """'해' 모노그램(사선 절개) 작은 아이콘. px = 한 변 길이."""
    r = round(px * 0.23)
    fs = round(px * 0.72)
    dx, dy = max(1, round(px * 0.04)), max(1, round(px * 0.03))
    return (
        f'<span style="flex:none;display:inline-flex;align-items:center;justify-content:center;'
        f'width:{px}px;height:{px}px;border-radius:{r}px;background:{INK};box-shadow:0 0 0 {max(2, px // 18)}px {ring};'
        f'overflow:hidden;vertical-align:middle">'
        f'<span style="position:relative;display:inline-block;font-weight:900;font-size:{fs}px;line-height:1;'
        f"font-family:'Pretendard','Noto Sans KR',sans-serif\">"
        f'<span style="visibility:hidden">해</span>'
        f'<span style="position:absolute;inset:0;color:#fff;clip-path:polygon(0 0,100% 0,100% 30%,0 70%)">해</span>'
        f'<span style="position:absolute;inset:0;color:{YELLOW};clip-path:polygon(0 70%,100% 30%,100% 100%,0 100%);'
        f'transform:translate({dx}px,{dy}px)">해</span></span></span>'
    )


def pill(font_px=30, dark=False, pad="12px 26px 12px 14px"):
    """왼쪽 위 브랜드 알약: '해' 아이콘 + 경매해부학."""
    bg, fg = (INK, YELLOW) if dark else (YELLOW, INK)
    return (
        f'<span style="display:inline-flex;align-items:center;gap:{round(font_px * 0.45)}px;background:{bg};color:{fg};'
        f'font-weight:900;font-size:{font_px}px;padding:{pad};border-radius:999px;line-height:1">'
        f'{mono(round(font_px * 1.35))}{NAME}</span>'
    )
