#!/usr/bin/env python3
"""Vintage camcorder lyric video: 38 s song + user's own clips + scattered lowercase lyrics.
Usage: python3 render.py [--preview SECONDS]
"""
import os, random, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
FPS, W, H = 30, 1080, 1920
DUR = 38.0
PREVIEW = float(sys.argv[sys.argv.index("--preview") + 1]) if "--preview" in sys.argv else None
LIMIT = min(DUR, PREVIEW) if PREVIEW else DUR

# ---------------------------------------------------------------- lyrics (word start times from Whisper, mapped to the real lyrics)
LINES = [
    ("i was thinking we were so perfect", [3.0, 3.2, 3.35, 3.7, 3.96, 4.14, 4.44]),
    ("but your love it got me uncertain", [6.3, 6.88, 7.16, 7.46, 7.64, 7.88, 8.1]),
    ("moving shady like your persecution", [10.3, 10.86, 11.3, 11.78, 12.02]),
    ("i hate the fact you my obsession", [13.92, 14.42, 14.7, 14.86, 15.04, 15.36, 15.86]),
    ("i do need protection", [17.08, 17.28, 17.52, 17.76]),
    ("your lust is infectious", [19.06, 19.18, 19.54, 19.74]),
    ("you change my perspective", [20.88, 21.1, 21.46, 21.62]),
    ("from loving to hating", [22.74, 22.98, 23.3, 23.62]),
    ("i need some protection", [24.8, 24.95, 25.24, 25.52]),
    ("your love was your weapon", [26.84, 26.94, 27.3, 27.52, 27.78]),
    ("and am just a target", [28.72, 28.98, 29.18, 29.38, 29.6]),
    ("guess am just your target", [29.98, 30.46, 30.96, 31.24, 31.58]),
    ("just let me know", [32.2, 32.52, 33.04, 33.32]),
    ("if you wanna go", [34.24, 34.54, 34.84, 35.2]),
    ("let me know", [36.32, 36.92, 37.18]),
]

# ---------------------------------------------------------------- shots: (start, clip, source_sec, window_height, grade)
SHOTS = [
    (0.0,  2, 1.0,  760,  "nv"),
    (1.5,  1, 3.0,  900,  "vint"),
    (3.0,  6, 4.0,  1350, "vint"),
    (4.6,  4, 2.0,  900,  "warm"),
    (6.3,  2, 8.0,  1080, "vint"),
    (8.2,  3, 0.5,  760,  "vint"),
    (10.3, 5, 0.5,  1350, "vint"),
    (12.0, 1, 10.0, 900,  "nv"),
    (13.9, 6, 20.0, 1080, "vint"),
    (15.8, 4, 8.0,  760,  "vint"),
    (17.0, 7, 8.0,  1350, "nv"),
    (19.0, 2, 14.0, 900,  "vint"),
    (20.8, 1, 15.0, 1080, "warm"),
    (22.7, 3, 3.0,  1350, "vint"),
    (24.8, 6, 32.0, 900,  "nv"),
    (26.8, 5, 2.0,  760,  "warm"),
    (28.7, 4, 10.0, 1080, "vint"),
    (30.0, 1, 5.0,  900,  "vint"),
    (32.2, 6, 38.0, 1350, "vint"),
    (34.2, 7, 11.0, 900,  "nv"),
    (36.3, 5, 2.5,  1080, "warm"),
]

NOISE = "noise=alls=20:allf=t+u"
GRADES = {
    "vint": "eq=contrast=1.12:saturation=0.8:gamma=1.05,curves=preset=vintage,gblur=sigma=0.9,rgbashift=rh=-2:bh=2," + NOISE + ",vignette=PI/4",
    "warm": "eq=contrast=1.1:saturation=0.9,colorbalance=rs=.12:rm=.08:bs=-.14:bm=-.08,curves=preset=vintage,gblur=sigma=0.9,rgbashift=rh=-2:bh=2," + NOISE + ",vignette=PI/4",
    "nv":   "format=gray,eq=contrast=1.45:brightness=0.04:gamma=1.1,format=rgb24,colorchannelmixer=rr=.74:gg=.95:bb=.72,gblur=sigma=1.1,"
            "eq=brightness='0.025*sin(t*47)':eval=frame," + NOISE + ",vignette=PI/3.6",
}

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("FAILED: " + " ".join(cmd) + "\n" + r.stderr[-1500:])

def render_shot(i, t0, t1, clip, at, wh, grade, seg):
    nf = max(round((t1 - t0) * FPS), 3); D = nf / FPS
    k = 0.09
    fc = {1: .42, 2: .65, 3: .5, 4: .62, 5: .62, 6: .65, 7: .55}[clip]
    yb = min(max((fc * H - wh / 2) / (H - wh), 0), 1)
    vf = (f"fps={FPS},scale={W}:{wh}:force_original_aspect_ratio=increase,"
          f"scale=w='iw*(1+{k}*t/{D:.3f})':h=-2:eval=frame,"
          f"crop={W}:{wh}:'(iw-{W})/2+3*sin(t*21)':'(ih-{wh})*{yb}+2*cos(t*17)',"
          f"{GRADES[grade]},setsar=1,pad={W}:{H}:0:{(H-wh)//2}:black,format=yuv420p")
    out = os.path.join(seg, f"s{i:03d}.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{at:.3f}", "-i", f"src/c{clip}.mp4", "-frames:v", str(nf), "-vf", vf,
         "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", out])
    return out

def build_ass(path):
    rnd = random.Random(7)
    font, size = "FreeSans", 56
    ts = lambda t: f"{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}"
    hdr = (f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 2\n\n[V4+ Styles]\n"
           "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
           f"Style: L,{font},{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,0,0,1,0,3,4,0,0,0,1\n\n"
           "[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n")
    ev = []
    for li, (text, times) in enumerate(LINES):
        words = text.split()
        nxt = LINES[li + 1][1][0] if li + 1 < len(LINES) else DUR
        end = min(times[-1] + 1.1, nxt - 0.05)
        nrows = 2 if len(words) <= 6 else 3
        per = -(-len(words) // nrows)
        rows = [list(range(r * per, min((r + 1) * per, len(words)))) for r in range(nrows)]
        rows = [r for r in rows if r]
        base_y = 905 + rnd.randint(-70, 70)
        for ri, idxs in enumerate(rows):
            y = base_y + (ri - (len(rows) - 1) / 2) * 66
            k = len(idxs); slot = 900 / k
            for j, wi in enumerate(idxs):
                ww = 27 * len(words[wi])
                x = 80 + j * slot + rnd.random() * max(slot - ww - 20, 0)
                x = min(x, W - 70 - ww)
                ev.append("Dialogue: 0,%s,%s,L,,0,0,0,,{\\an4\\pos(%d,%d)\\fad(90,0)}%s"
                          % (ts(times[wi]), ts(end), x, y, words[wi]))
    open(path, "w", encoding="utf-8").write(hdr + "\n".join(ev))

def main():
    seg = os.path.join(ROOT, "segs"); shutil.rmtree(seg, ignore_errors=True); os.makedirs(seg)
    lst = []
    for i, (t0, clip, at, wh, grade) in enumerate(SHOTS):
        if t0 >= LIMIT: break
        t1 = min(SHOTS[i + 1][0] if i + 1 < len(SHOTS) else DUR, LIMIT)
        print(f"shot {i+1}/{len(SHOTS)} t={t0} clip{clip}@{at} {wh}px {grade}", flush=True)
        lst.append("file '" + render_shot(i, t0, t1, clip, at, wh, grade, seg) + "'")
    open(os.path.join(seg, "list.txt"), "w").write("\n".join(lst))
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(seg, "list.txt"), "-c", "copy", "video_only.mp4"])
    build_ass("lyrics.ass")
    out = "LMK_Vintage_Lyric_Video" + ("_PREVIEW" if PREVIEW else "") + ".mp4"
    run(["ffmpeg", "-v", "error", "-y", "-i", "video_only.mp4", "-i", "song.m4a",
         "-vf", "ass=lyrics.ass:fontsdir=/usr/share/fonts", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-r", str(FPS),
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", f"{LIMIT:.3f}", "-movflags", "+faststart", out])
    print("DONE ->", out)

main()
