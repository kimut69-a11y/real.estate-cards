#!/usr/bin/env python3
"""경매 카드 '입지 포인트' 지도 배경을 OpenStreetMap 타일로 만든다 (GitHub Actions에서 실행).

입력: posts/mapjobs/A<YYYYMMDD>.json
  {"id": 20261129, "location": {"headline": "...", "points": [...], "note": "...",
     "pins": [{"lat": 35.33, "lon": 129.01, "label": "단지명", "e": "🏠", "main": true},
              {"lat": .., "lon": .., "label": "OO초", "e": "🏫"}]}}
출력: cards/bg/A<id>-map.jpg (1080x1350), job 파일의 location에 map_image·shift·핀 x,y 채움,
      assets/maps/status/A<id>.txt ("OK ..." 또는 "MAP 실패: ...")
사용법: python3 tools/osm_map.py posts/mapjobs/A20261129.json
"""
import io, json, math, os, sys, time, urllib.request
from PIL import Image, ImageEnhance, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1080, 1350
SCALE = 1.5                      # 타일을 1.5배로 키워 글자가 보이게 (1080px ≈ 720 타일px)
PIN_BOX = (170, 500, 910, 770)   # 핀 끝이 들어가야 하는 영역 (제목 상자 아래 ~ 하단 어두운 패널 위)
UA = "real.estate-cards-map/1.0 (+https://github.com/kimut69-a11y/real.estate-cards)"


def world_px(lat, lon, z):
    n = 256 * 2 ** z
    x = (lon + 180) / 360 * n
    s = math.sin(math.radians(lat))
    y = (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n
    return x, y


def fetch_tile(z, x, y, cache={}):
    key = (z, x, y)
    if key not in cache:
        url = f"https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        last = None
        for i in range(3):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=20) as r:
                    cache[key] = Image.open(io.BytesIO(r.read())).convert("RGB")
                break
            except Exception as e:  # noqa
                last = e
                time.sleep(2)
        else:
            raise RuntimeError(f"타일 받기 실패 {url}: {last}")
        time.sleep(0.2)
    return cache[key]


def layout(pins, z):
    """줌 z에서 핀들을 PIN_BOX 가운데에 놓았을 때 화면 좌표. 다 들어가면 좌표, 아니면 None."""
    pts = [tuple(c * SCALE for c in world_px(p["lat"], p["lon"], z)) for p in pins]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    bx0, by0, bx1, by1 = PIN_BOX
    if max(xs) - min(xs) > (bx1 - bx0) or max(ys) - min(ys) > (by1 - by0):
        return None
    ox = (min(xs) + max(xs)) / 2 - (bx0 + bx1) / 2   # 화면 (0,0)의 (확대된) 월드 좌표
    oy = (min(ys) + max(ys)) / 2 - (by0 + by1) / 2
    return ox, oy, [(x - ox, y - oy) for x, y in pts]


def box(p, x, y):
    w = 90 + 36 * len(p["label"]) + (30 if p.get("main") else 0)
    h = 110 if p.get("main") else 90
    return x - w / 2, y - h - 22, x + w / 2, y


def fits(pins, z):
    """줌 z에서 모든 핀이 PIN_BOX 안에 들어가고 라벨끼리 안 겹치면 layout, 아니면 None."""
    lay = layout(pins, z)
    if not lay:
        return None
    bs = [box(p, x, y) for p, (x, y) in zip(pins, lay[2])]
    for i in range(len(bs)):
        for j in range(i):
            a, c = bs[i], bs[j]
            if not (a[2] < c[0] - 8 or a[0] > c[2] + 8 or a[3] < c[1] - 8 or a[1] > c[3] + 8):
                return None
    return lay


ZOOMS = (17, 16, 15, 14, 18)  # 18은 핀이 너무 가까워 겹칠 때만


def best(pins):
    for z in ZOOMS[1:] if len(pins) == 1 else ZOOMS:
        lay = fits(pins, z)
        if lay:
            return z, lay
    return None


def render(job_path):
    job = json.load(open(job_path, encoding="utf-8"))
    pid = str(job["id"])
    loc = job["location"]
    pins = loc["pins"]
    for p in pins:
        float(p["lat"]); float(p["lon"])
    main = [p for p in pins if p.get("main")][:1] or pins[:1]
    kept = list(main)
    for p in pins:  # 넘겨받은 순서(중요한 강점 먼저)대로, 함께 들어가는 핀만 추가
        if p not in kept and best(kept + [p]):
            kept.append(p)
    dropped = [p["label"] for p in pins if p not in kept]
    z, (ox, oy, screen) = best(kept)
    loc["pins"] = kept
    t = 256
    x0, y0 = ox / SCALE, oy / SCALE
    x1, y1 = (ox + W) / SCALE, (oy + H) / SCALE
    tx0, ty0, tx1, ty1 = int(x0 // t), int(y0 // t), int(x1 // t), int(y1 // t)
    canvas = Image.new("RGB", ((tx1 - tx0 + 1) * t, (ty1 - ty0 + 1) * t), "white")
    for tx in range(tx0, tx1 + 1):
        for ty in range(ty0, ty1 + 1):
            canvas.paste(fetch_tile(z, tx, ty), ((tx - tx0) * t, (ty - ty0) * t))
    crop = canvas.crop((round(x0 - tx0 * t), round(y0 - ty0 * t), round(x1 - tx0 * t), round(y1 - ty0 * t)))
    img = crop.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.0))
    img = ImageEnhance.Color(img).enhance(0.8)
    rel = f"cards/bg/A{pid}-map.jpg"
    os.makedirs(os.path.join(ROOT, "cards/bg"), exist_ok=True)
    img.save(os.path.join(ROOT, rel), quality=86)
    for p, (sx, sy) in zip(kept, screen):
        p["x"], p["y"] = int(round(sx)), int(round(sy))
    loc["map_image"] = rel
    loc["shift"] = 0
    loc["zoom"] = z
    with open(job_path, "w", encoding="utf-8") as f:
        json.dump(job, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return pid, f"OK zoom={z} pins={len(kept)}" + (f" (겹쳐서 뺀 핀: {', '.join(dropped)})" if dropped else "")


def main():
    path = sys.argv[1]
    pid = os.path.basename(path).split(".")[0].lstrip("A")
    st_dir = os.path.join(ROOT, "assets/maps/status")
    os.makedirs(st_dir, exist_ok=True)
    try:
        pid, msg = render(path)
    except Exception as e:  # 실패해도 상태 파일을 남겨 기다리는 작업이 바로 알 수 있게
        msg = f"MAP 실패: {e}"
    open(os.path.join(st_dir, f"A{pid}.txt"), "w", encoding="utf-8").write(msg + "\n")
    print(msg)


if __name__ == "__main__":
    main()
