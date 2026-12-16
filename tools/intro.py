#!/usr/bin/env python3
"""경매해부학 로고 인트로 (2.5초) 만들기·넣기.

  python3 tools/intro.py build                 → assets/intro/intro.mp4 (1920x1080, 30fps, 효과음 포함)
  python3 tools/intro.py insert <영상> <출력> [초]
      영상의 첫 장면('결과부터') 뒤에 인트로를 끼운다. 초는 렌더 로그의 'slide 0 Ns' 대략값이면 되고,
      그 근처 암전(fadeblack) 중 가장 어두운 프레임을 찾아 프레임 단위로 자른다(앞 장면이 인트로 뒤에 다시 보이지 않게).
      끝나면 이음새 앞뒤 프레임 밝기를 검사해 밝은 프레임이 있으면 실패로 멈춘다. 이후 챕터 시각은 +2.5초.
순서: slides.py 렌더 → intro.py insert → bgm_mix.sh (BGM은 인트로까지 덮도록 마지막에 섞는다)."""
import os, sys, subprocess, shutil, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "intro", "intro.mp4")
DUR, FPS, W, H = 2.5, 30, 1920, 1080


def sh(cmd):
    subprocess.run(cmd, check=True)


def build():
    from playwright.sync_api import sync_playwright
    tmp = tempfile.mkdtemp()
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--allow-file-access-from-files"])
        pg = br.new_page(viewport={"width": W, "height": H})
        pg.goto("file://" + os.path.join(ROOT, "youtube", "design", "intro.html"))
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(300)
        pg.evaluate("document.getAnimations().forEach(a=>a.pause())")
        n = int(DUR * FPS)
        for i in range(n):
            t = i * 1000 / FPS
            pg.evaluate(f"document.getAnimations().forEach(a=>a.currentTime={t})")
            pg.screenshot(path=f"{tmp}/f{i:04d}.jpg", type="jpeg", quality=92)
        br.close()
    # 효과음: 0.55초 '슥'(필터 노이즈 스윕) + 0.85초 낮은 '툭'
    sfx = f"{tmp}/sfx.wav"
    sh(["ffmpeg", "-v", "error", "-y",
        "-f", "lavfi", "-i", f"anoisesrc=d=0.3:c=pink:a=0.5,highpass=f=1800,lowpass=f=7000,afade=t=in:d=0.08,afade=t=out:st=0.12:d=0.18,adelay=550|550",
        "-f", "lavfi", "-i", "sine=f=90:d=0.25,afade=t=out:st=0.03:d=0.22,volume=1.4,adelay=850|850",
        "-filter_complex", f"[0][1]amix=inputs=2:normalize=0,apad,atrim=0:{DUR},volume=0.55,aformat=sample_rates=48000:channel_layouts=stereo[a]",
        "-map", "[a]", sfx])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    sh(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{tmp}/f%04d.jpg", "-i", sfx,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", OUT])
    shutil.rmtree(tmp)
    print("OK", OUT)


def probe(path, what):
    return subprocess.run(["ffprobe", "-v", "error", "-select_streams", what[0], "-show_entries",
                           f"stream={what[1]}", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip().split("\n")[0]


def yavg(video, t0, dur):
    """[t0, t0+dur) 구간 프레임별 평균 밝기 [(시각, Y)]."""
    r = subprocess.run(["ffmpeg", "-v", "info", "-ss", f"{max(0, t0):.3f}", "-i", video, "-t", f"{dur:.3f}", "-an",
                        "-vf", "scale=64:36,signalstats,metadata=print:key=lavfi.signalstats.YAVG", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    out, t = [], None
    for line in r.splitlines():
        if "pts_time:" in line:
            t = float(line.split("pts_time:")[1].split()[0]) + max(0, t0)
        elif "YAVG=" in line and t is not None:
            out.append((t, float(line.split("YAVG=")[1])))
    return out


def find_cut(video, approx):
    """첫 장면과 둘째 장면 사이 암전(fadeblack)에서 가장 어두운 프레임을 찾고, 그 프레임 '다음' 시각을 자를 곳으로 돌려준다.
    (가장 어두운 프레임까지 앞 조각에 넣으면 앞 장면은 완전히 꺼진 뒤 끝나고, 뒤 조각은 둘째 장면 페이드인부터 시작한다.)"""
    fps = eval(probe(video, ("v:0", "r_frame_rate")))
    frames = yavg(video, approx - 1.5, 3.5)
    t, y = min(frames, key=lambda f: f[1])
    if y > 18:
        raise SystemExit(f"암전 프레임을 못 찾음(최저 밝기 {y:.1f} @ {t:.3f}s) — 자르지 않음")
    k = round(t * fps)
    return (k + 1) / fps, t, y, fps


def insert(video, out, at):
    """첫 장면 뒤 암전 프레임에서 정확히 잘라 인트로를 끼운다. at 은 대략값(렌더 로그 slide 0 초)이면 된다.
    메모리를 적게 쓰도록 세 조각(앞·인트로·뒤)을 같은 형식으로 따로 인코딩한 뒤 이어 붙이고, 이음새를 검사한다."""
    if not os.path.exists(OUT):
        build()
    cut, tdark, ydark, fps = find_cut(video, float(at))
    w, h = probe(video, ("v:0", "width")), probe(video, ("v:0", "height"))
    tmp = tempfile.mkdtemp()
    enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(int(fps)),
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-threads", "2"]
    sh(["ffmpeg", "-v", "error", "-y", "-i", video, "-frames:v", str(round(cut * fps)), "-t", f"{cut:.6f}", *enc, f"{tmp}/a.mp4"])
    sh(["ffmpeg", "-v", "error", "-y", "-i", OUT, "-vf", f"scale={w}:{h},setsar=1", *enc, f"{tmp}/b.mp4"])
    sh(["ffmpeg", "-v", "error", "-y", "-ss", f"{cut:.6f}", "-i", video, *enc, f"{tmp}/c.mp4"])
    with open(f"{tmp}/list.txt", "w") as f:
        f.write("file 'a.mp4'\nfile 'b.mp4'\nfile 'c.mp4'\n")
    sh(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{tmp}/list.txt", "-c", "copy",
        "-movflags", "+faststart", out])
    # 이음새 검사(검정 기준 Y≤18: 제한 범위 검정=16, 슬라이드 암전≈2): 앞 조각 마지막 프레임 / 인트로 첫·마지막 프레임 / 뒤 조각 첫 프레임이 모두 어두워야 한다
    n_a = round(cut * fps)
    n_b = int(DUR * fps)
    fr = yavg(out, cut - 3 / fps, DUR + 6 / fps)
    idx = {round(t * fps): y for t, y in fr}
    checks = {"앞 장면 끝": idx.get(n_a - 1), "인트로 첫": idx.get(n_a), "인트로 끝": idx.get(n_a + n_b - 1), "다음 장면 첫": idx.get(n_a + n_b)}
    shutil.rmtree(tmp)
    print(f"암전 프레임 {tdark:.3f}s(밝기 {ydark:.1f}) → {cut:.3f}s 에서 자름")
    print("이음새 밝기", {k: (None if v is None else round(v, 1)) for k, v in checks.items()})
    bad = {k: v for k, v in checks.items() if v is None or v > 18}
    if bad:
        raise SystemExit(f"이음새 검사 실패 {bad} — 다시 확인 필요")
    print("OK", out, f"(인트로 {DUR}s @ {cut:.3f}s, 이후 챕터 +{DUR}s)")


if __name__ == "__main__":
    if sys.argv[1:2] == ["build"]:
        build()
    elif sys.argv[1:2] == ["insert"] and len(sys.argv) >= 5:
        insert(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        print(__doc__); sys.exit(1)
