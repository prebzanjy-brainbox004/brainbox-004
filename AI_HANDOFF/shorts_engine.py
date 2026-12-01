#!/usr/bin/env python3
"""
SHORTS ENGINE - turns a voiceover + YouTube clips + a JSON edit plan into a finished
vertical YouTube Short (1080x1920, 60 fps) with animated captions, effects and sound design.

Any AI (or human) only has to WRITE THE PLAN (plan.json). This script does all the editing.

Commands (run from anywhere):
  python shorts_engine.py transcribe <project_dir>              -> words.json + transcript.txt (word timestamps)
  python shorts_engine.py info       <url> [<url> ...]          -> duration + title of each link (no download)
  python shorts_engine.py download   <project_dir> <url> [...]  -> src/clip1.mp4, src/clip2.mp4 ... (in the order given)
  python shorts_engine.py scan       <project_dir> <clip#> [start end step]  -> ref/sheet_clip#.jpg contact sheet
  python shorts_engine.py bars       <project_dir>              -> detected picture area (letterbox) of every clip
  python shorts_engine.py frame      <project_dir> <clip#> <sec> [<clip#> <sec> ...] -> ref/frames.jpg (check shots)
  python shorts_engine.py render     <plan.json> [--preview SECONDS]
  python shorts_engine.py check      <output.mp4>               -> ref/check_*.jpg contact sheet of the result

Requirements: Python 3.10+, ffmpeg + ffprobe (with libass) on PATH, `pip install faster-whisper yt-dlp yt-dlp-ejs`,
and (recommended) Deno for yt-dlp. Font: Impact (Windows has it; on Linux/macOS install it or set captions.font).
See PLAN_FORMAT in the guide (AI_HANDOFF_UNIVERSAL.md) for every plan field.
"""
import glob, json, os, re, shutil, subprocess, sys

# ----------------------------------------------------------------- helpers
def run(cmd, cwd=None, quiet=True):
    r = subprocess.run(cmd, cwd=cwd, capture_output=quiet, text=True)
    if r.returncode != 0:
        raise SystemExit(f"Command failed:\n{' '.join(map(str, cmd))}\n{(r.stderr or '')[-1500:]}")
    return r.stdout if quiet else ""

def probe_duration(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).strip())

def probe_dims(path):
    w, h = run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height",
                "-of", "csv=p=0", path]).strip().split(",")[:2]
    return int(w), int(h)

def font_file():
    for f in [r"C:\Windows\Fonts\impact.ttf", "/usr/share/fonts/truetype/msttcorefonts/Impact.ttf",
              "/usr/share/fonts/truetype/Impact.ttf",
              "/data/data/com.termux/files/usr/share/fonts/truetype/Impact.ttf",
              "/Library/Fonts/Impact.ttf", "/System/Library/Fonts/Supplemental/Impact.ttf"]:
        if os.path.exists(f):
            return f.replace("\\", "/").replace(":", "\\:")
    return None

def hex_to_ass(hexcol):
    h = hexcol.lstrip("#")
    return f"&H00{h[4:6]}{h[2:4]}{h[0:2]}&".upper()

# ----------------------------------------------------------------- transcribe
def cmd_transcribe(pdir, model="small"):
    from faster_whisper import WhisperModel
    audio = os.path.join(pdir, "narration.mp3")
    m = WhisperModel(model, device="cpu", compute_type="int8")
    segs, _ = m.transcribe(audio, word_timestamps=True, language="en")
    words = [(w.word.strip(), round(w.start, 2), round(w.end, 2)) for s in segs for w in s.words]
    json.dump(words, open(os.path.join(pdir, "words.json"), "w"))
    txt = " ".join(f"{t}@{s}" for t, s, e in words)
    open(os.path.join(pdir, "transcript.txt"), "w", encoding="utf-8").write(txt)
    print(f"duration {probe_duration(audio):.2f}s, {len(words)} words\n")
    print(txt)

# ----------------------------------------------------------------- download / info
def cmd_info(urls):
    for u in urls:
        out = subprocess.run(["yt-dlp", "--skip-download", "--no-warnings", "--print", "%(duration)s s | %(title)s", u],
                             capture_output=True, text=True)
        print(u, "->", (out.stdout or out.stderr).strip().splitlines()[-1] if (out.stdout or out.stderr) else "?")

def cmd_download(pdir, urls, max_h=1080):
    os.makedirs(os.path.join(pdir, "src"), exist_ok=True)
    for i, u in enumerate(urls, 1):
        out = os.path.join(pdir, "src", f"clip{i}.%(ext)s")
        fmt = f"bv*[height<={max_h}][ext=mp4]+ba/bv*[height<={max_h}]+ba/b"
        r = subprocess.run(["yt-dlp", "--no-simulate", "-q", "--no-warnings", "-f", fmt, "--merge-output-format", "mp4", "-o", out, u])
        if r.returncode != 0:   # fallback client (lower quality but works when YouTube blocks the default)
            subprocess.run(["yt-dlp", "--no-simulate", "-q", "--no-warnings", "--extractor-args", "youtube:player_client=android",
                            "-f", fmt, "--merge-output-format", "mp4", "-o", out, u])
        f = os.path.join(pdir, "src", f"clip{i}.mp4")
        print(f"clip{i}:", f"{probe_dims(f)} {probe_duration(f):.0f}s" if os.path.exists(f) else "FAILED (update yt-dlp: pip install -U yt-dlp yt-dlp-ejs)")

# ----------------------------------------------------------------- scanning
def _tile(paths, cols, out):
    tmp = os.path.join(os.path.dirname(out), "_tile")
    shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    for i, p in enumerate(paths):
        shutil.copy(p, os.path.join(tmp, f"{i:04d}.jpg"))
    rows = (len(paths) + cols - 1) // cols
    run(["ffmpeg", "-v", "error", "-y", "-framerate", "1", "-i", os.path.join(tmp, "%04d.jpg"),
         "-vf", f"tile={cols}x{rows}", "-frames:v", "1", out])
    shutil.rmtree(tmp, ignore_errors=True)

def _grab(src, t, label, out, w=170):
    ff = font_file()
    dt = f",drawtext=fontfile='{ff}':text='{label}':fontsize=17:fontcolor=yellow:box=1:boxcolor=black@0.7:x=2:y=2" if ff else ""
    h = int(w * 9 / 16) // 2 * 2
    run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", src, "-frames:v", "1",
         "-vf", f"scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={w}:{h}:-1:-1{dt}", out])

def cmd_scan(pdir, clip, start=None, end=None, step=None):
    src = os.path.join(pdir, "src", f"clip{clip}.mp4"); dur = probe_duration(src)
    start = float(start or 0); end = float(end or dur)
    step = float(step or max(1.0, round((end - start) / 90, 1)))
    ref = os.path.join(pdir, "ref"); tmp = os.path.join(ref, f"_s{clip}")
    shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    paths, t, i = [], start, 0
    while t < end:
        p = os.path.join(tmp, f"{i:04d}.jpg"); _grab(src, t, f"{t:g}", p); paths.append(p); t += step; i += 1
    out = os.path.join(ref, f"sheet_clip{clip}.jpg"); _tile(paths, 15, out); shutil.rmtree(tmp, ignore_errors=True)
    print(out, f"({len(paths)} frames, every {step}s)")

def cmd_frame(pdir, pairs):
    ref = os.path.join(pdir, "ref"); tmp = os.path.join(ref, "_f"); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    paths = []
    for i in range(0, len(pairs), 2):
        c, t = pairs[i], pairs[i + 1]
        p = os.path.join(tmp, f"{i:04d}.jpg"); _grab(os.path.join(pdir, "src", f"clip{c}.mp4"), t, f"c{c} {t}", p, w=320); paths.append(p)
    out = os.path.join(ref, "frames.jpg"); _tile(paths, 4, out); shutil.rmtree(tmp, ignore_errors=True); print(out)

def cmd_bars(pdir):
    for f in sorted(glob.glob(os.path.join(pdir, "src", "clip*.mp4")), key=lambda x: int(re.findall(r"\d+", os.path.basename(x))[0])):
        d = probe_duration(f)
        r = subprocess.run(["ffmpeg", "-ss", str(min(30, d / 3)), "-t", "40", "-i", f, "-vf", "fps=1,cropdetect=limit=24:round=2",
                            "-f", "null", "-"], capture_output=True, text=True)
        crops = re.findall(r"crop=(\d+:\d+:\d+:\d+)", r.stderr)
        best = max(set(crops), key=crops.count) if crops else "?"
        w, h, x, y = (best.split(":") + ["", "", "", ""])[:4]
        print(f"{os.path.basename(f)}: size {probe_dims(f)}  picture area -> box [{x}, {y}, {w}, {h}]")

def cmd_check(video):
    ref = os.path.join(os.path.dirname(os.path.abspath(video)), "ref"); os.makedirs(ref, exist_ok=True)
    out = os.path.join(ref, "check_" + os.path.splitext(os.path.basename(video))[0] + ".jpg")
    rows = max(1, int(probe_duration(video) / 2 / 16) + 1)
    run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf", f"fps=1/2,scale=150:-1,tile=16x{rows}", "-frames:v", "1", out])
    print(out, "| duration", probe_duration(video))

# ----------------------------------------------------------------- render
GRADES = {
    "default": "eq=contrast=1.10:saturation=1.25,vignette=PI/5",
    "red":     "colorbalance=rs=.28:rm=.22:gs=-.10:bs=-.18,eq=contrast=1.15:saturation=1.1",
    "warm":    "colorbalance=rs=.10:gs=.03:bs=-.12:rm=.06:bm=-.06,eq=contrast=1.05:saturation=1.18,vignette=PI/5",
    "cold":    "eq=contrast=1.08:saturation=0.55,colorbalance=rs=-.06:bs=.16:bm=.10:gm=.02,vignette=PI/4.5",
}
GLITCH = "rgbashift=rh=-9:bh=9:gv=4,noise=alls=16:allf=t"

def render_shot(i, sh, D, nf, plan, pdir, seg, fps, W=1080, H=1920):
    out = os.path.join(seg, f"s{i:03d}.mp4")
    grade = GRADES[sh.get("grade", "default")]
    k = sh.get("push", 0.12)
    enc = ["-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", out]
    if sh.get("black"):
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=black:s={W}x{H}:r={fps}", "-frames:v", str(nf)] + enc)
        return out
    if sh.get("image"):   # picture/meme insert: whole image over a blurred copy, slow zoom + shake
        img = os.path.join(pdir, sh["image"])
        fc = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3,eq=brightness=-0.25[bg];"
              f"[0:v]scale={W-80}:-2,scale=w='iw*(1+0.08*t/{D:.3f})':h='ih*(1+0.08*t/{D:.3f})':eval=frame[fg];"
              f"[bg][fg]overlay=x='(W-w)/2+20*sin(t*70)*exp(-t*7)':y='(H-h)/2-140+14*cos(t*63)*exp(-t*7)'"
              f"{',fade=t=in:st=0:n=6:color=white' if sh.get('flash') else ''},setsar=1,format=yuv420p[v]")
        run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", str(fps), "-t", f"{D+0.2:.3f}", "-i", img,
             "-filter_complex", fc, "-map", "[v]", "-frames:v", str(nf), "-r", str(fps)] + enc)
        return out
    src_id = str(sh["src"]); src = plan["sources"][src_id]
    path = os.path.join(pdir, src["file"])
    bx, by, bw, bh = sh.get("box") or src.get("box") or (0, 0, *probe_dims(path))
    ss = float(sh["at"])
    if sh.get("fit"):   # wide shot: whole frame across the middle over a blurred copy of itself
        ins = sh.get("inset", 0.0)
        ix, iy, iw, ih = bx + bw * ins, by + bh * ins, bw * (1 - 2 * ins), bh * (1 - 2 * ins)
        fc = (f"[0:v]fps={fps},crop={iw:.0f}:{ih:.0f}:{ix:.0f}:{iy:.0f},{grade},split[a][b];"
              f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=28:3,eq=brightness=-0.22[bg];"
              f"[b]scale=w='{W}*(1+{k}*t/{D:.3f})':h=-2:eval=frame[fg];"
              f"[bg][fg]overlay=x='(W-w)/2':y='(H-h)/2-{H//13}'{',fade=t=in:st=0:n=8:color=white' if sh.get('flash') else ''},setsar=1,format=yuv420p[v]")
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ss:.3f}", "-i", path, "-filter_complex", fc,
             "-map", "[v]", "-frames:v", str(nf)] + enc)
        return out
    ch = bh; cw = bh * 9 / 16
    cx = bx + (bw - cw) * sh.get("xb", 0.5); cy = by
    zb = sh.get("zoom", 1.07 if sh.get("shake") else 1.0)
    pz = "0.16*(1-exp(-t*28))" if sh.get("punch") else "0"
    shx = shy = "0"
    if sh.get("shake"):
        shx, shy = "24*exp(-t*6)*sin(t*85)", "17*exp(-t*6)*cos(t*73)"
    vf = [f"fps={fps}", f"crop={cw:.1f}:{ch}:{cx:.1f}:{cy}",
          f"scale=w='{W}*({zb}+{pz}+{k}*t/{D:.3f})':h='{H}*({zb}+{pz}+{k}*t/{D:.3f})':eval=frame:flags=bicubic",
          f"crop={W}:{H}:x='(in_w-{W})/2+{shx}':y='(in_h-{H})/2+{shy}'", grade]
    if sh.get("glitch"): vf.append(GLITCH)
    if sh.get("flash"): vf.append("fade=t=in:st=0:n=8:color=white")
    vf += ["setsar=1", "format=yuv420p"]
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ss:.3f}", "-i", path, "-frames:v", str(nf), "-vf", ",".join(vf)] + enc)
    return out

def build_captions(plan, pdir, limit, W=1080, H=1920):
    cap = plan.get("captions", {})
    words = []
    for t, a, b in json.load(open(os.path.join(pdir, plan.get("words", "words.json")))):
        if t.startswith(("-", ",")) and words:
            words[-1][0] += t; words[-1][2] = b; continue
        words.append([t, a, b])
    # multi-word replacements, e.g. [["foreskinned","at"],["foreshadowed","it"]]
    for old, new in cap.get("replace_sequences", []):
        n = len(old)
        for i in range(len(words) - n + 1):
            if [re.sub(r"[.,!?]$", "", w[0]).lower() for w in words[i:i + n]] == [o.lower() for o in old]:
                for j in range(n):
                    p = re.search(r"[.,!?]$", words[i + j][0]); words[i + j][0] = new[j] + (p.group(0) if p else "")
    fix = {k.lower(): v for k, v in cap.get("fix", {}).items()}
    for w in words:
        key = re.sub(r"[^a-z0-9']", "", w[0].lower()); key2 = key.replace("'", "")
        p = re.search(r"[.,!?]$", w[0])
        if key in fix or key2 in fix:
            w[0] = fix.get(key, fix.get(key2)) + (p.group(0) if p else "")
    keys = {re.sub(r"[^a-z0-9]", "", k.lower()) for k in cap.get("emphasis_words", [])}
    hi, em = hex_to_ass(cap.get("highlight", "#9BE7FF")), hex_to_ass(cap.get("emphasis_color", "#FF3B3B"))
    n_words, maxc = cap.get("words_per_line", 3), cap.get("max_chars", 15)
    groups, cur = [], []
    clen = lambda c: sum(len(re.sub(r"[.,!?]$", "", x[0])) for x in c) + len(c) - 1
    for x in words:
        if cur and (len(cur) >= n_words or clen(cur + [x]) > maxc):
            groups.append(cur); cur = []
        cur.append(x)
        if re.search(r"[.,!?]$", x[0]): groups.append(cur); cur = []
    if cur: groups.append(cur)
    raw = []
    for g in groups:
        for i, x in enumerate(g):
            s = x[1]; e = g[i + 1][1] if i + 1 < len(g) else x[2] + 0.15
            parts = []
            for j, y in enumerate(g):
                wd = re.sub(r"[.,!?]$", "", y[0]).upper()
                if j == i:
                    col, sc = (em, 140) if re.sub(r"[^a-z0-9]", "", y[0].lower()) in keys else (hi, 118)
                    parts.append("{\\c%s\\fscx100\\fscy100\\t(0,90,\\fscx%d\\fscy%d)}%s{\\c&HFFFFFF&\\fscx100\\fscy100}" % (col, sc, sc, wd))
                else:
                    parts.append(wd)
            raw.append([s, e, " ".join(parts), i == 0])
    for k in range(len(raw) - 1): raw[k][1] = min(raw[k][1], raw[k + 1][0])   # never overlap
    ts = lambda t: f"{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}"
    font, size = cap.get("font", "Impact"), cap.get("size", 118)
    y = cap.get("y", round(H * 1290 / 1920))
    hdr = ("[Script Info]\nScriptType: v4.00+\nPlayResX: %d\nPlayResY: %d\nWrapStyle: 2\n\n[V4+ Styles]\n"
           "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
           f"Style: Cap,{font},{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,1,0,1,9,4,5,60,60,0,1\n\n"
           "[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n") % (W, H)
    ev = []
    cx = W // 2
    for s, e, text, first in raw:
        if s >= limit or e - s < 0.04: continue
        pop = "\\fscx70\\fscy70\\fad(50,0)\\t(0,120,\\fscx100\\fscy100)" if first else ""
        ev.append("Dialogue: 0,%s,%s,Cap,,0,0,0,,{\\an5\\pos(%d,%d)%s}%s" % (ts(s), ts(min(e, limit)), cx, y, pop, text))
    open(os.path.join(pdir, "caps.ass"), "w", encoding="utf-8").write(hdr + "\n".join(ev))

def cmd_render(plan_path, preview=None):
    plan = json.load(open(plan_path, encoding="utf-8"))
    base = os.path.dirname(os.path.abspath(plan_path))
    pdir = os.path.normpath(os.path.join(base, plan.get("project_dir", ".")))
    fps = plan.get("fps", 60)
    W = plan.get("width", 1080)
    H = plan.get("height", 1920)
    narration = os.path.join(pdir, plan.get("narration", "narration.mp3"))
    dur = probe_duration(narration)
    limit = min(dur, float(preview)) if preview else dur
    shots = sorted(plan["shots"], key=lambda s: s["t"])
    if shots and shots[0].get("flash"):
        print("NOTE: first shot has flash=true - the user's rule is no white flash at the start. Removing it.")
        shots[0]["flash"] = False
    seg = os.path.join(pdir, "segs"); shutil.rmtree(seg, ignore_errors=True); os.makedirs(seg)
    lst = []
    for i, sh in enumerate(shots):
        if sh["t"] >= limit: break
        t1 = min(shots[i + 1]["t"] if i + 1 < len(shots) else limit, limit)
        f0, f1 = round(sh["t"] * fps), round(t1 * fps)
        nf = max(f1 - f0, 3); D = nf / fps
        print(f"  shot {i+1}/{len(shots)}  t={sh['t']:.2f}  {sh.get('note','')}")
        lst.append("file '" + render_shot(i, sh, D, nf, plan, pdir, seg, fps, W, H).replace("\\", "/") + "'")
    open(os.path.join(seg, "list.txt"), "w").write("\n".join(lst))
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(seg, "list.txt"), "-c", "copy",
         os.path.join(pdir, "video_only.mp4")])
    build_captions(plan, pdir, limit, W, H)
    # final pass: captions + progress bar + audio mix (voice, ambient, bass hits, whooshes)
    amb = plan.get("ambient")
    amb_path = os.path.normpath(os.path.join(base, amb)) if amb else None
    booms = [t for t in plan.get("bass_hits", []) if t < limit]
    whoosh = [t for t in plan.get("whooshes", []) if t < limit]
    inputs = ["-i", "video_only.mp4", "-i", os.path.relpath(narration, pdir)]
    fc = ["[0:v]ass=caps.ass[c]"]
    nxt = 2
    if plan.get("progress_bar", True):
        inputs += ["-f", "lavfi", "-i", f"color=c=0x9BE7FF:s={W}x8:r={fps}:d={limit:.3f}"]
        fc += [f"[{nxt}:v]format=yuv420p[bar]", f"[c][bar]overlay=x='-w+w*t/{limit:.3f}':y=0:shortest=1[v]"]; nxt += 1
    else:
        fc += ["[c]null[v]"]
    mix = ["[1:a]"]
    if amb_path and os.path.exists(amb_path):
        inputs += ["-stream_loop", "-1", "-i", amb_path]
        fc.append(f"[{nxt}:a]volume={plan.get('ambient_volume', 0.18)},afade=t=in:d=1.5,afade=t=out:st={max(limit-2.5,0):.2f}:d=2.5[bg]")
        mix.append("[bg]"); nxt += 1
    for n, t in enumerate(booms):
        fc.append(f"aevalsrc='0.85*sin(2*PI*(46+120*exp(-t*13))*t)*exp(-t*5.2)':d=0.9:s=44100,adelay={int(t*1000)}|{int(t*1000)},volume=0.55[b{n}]")
        mix.append(f"[b{n}]")
    for n, t in enumerate(whoosh):
        st = max(t - 0.18, 0)
        fc.append(f"anoisesrc=d=0.4:c=pink:a=0.6:r=44100,highpass=f=700,lowpass=f=6000,afade=t=in:d=0.16,afade=t=out:st=0.16:d=0.24,adelay={int(st*1000)}|{int(st*1000)},volume=0.32[w{n}]")
        mix.append(f"[w{n}]")
    fc.append("".join(mix) + f"amix=inputs={len(mix)}:duration=first:dropout_transition=0:normalize=0[a]")
    out = os.path.normpath(os.path.join(base, plan.get("output", "Short.mp4")))
    if preview: out = os.path.splitext(out)[0] + "_PREVIEW.mp4"
    run(["ffmpeg", "-v", "error", "-y"] + inputs + ["-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-r", str(fps), "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-t", f"{limit:.3f}", "-movflags", "+faststart", out], cwd=pdir)
    print("DONE ->", out, f"({limit:.1f}s)")

# ----------------------------------------------------------------- CLI
if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: print(__doc__); sys.exit(0)
    c = a[0]
    if c == "transcribe": cmd_transcribe(a[1])
    elif c == "info": cmd_info(a[1:])
    elif c == "download": cmd_download(a[1], a[2:])
    elif c == "scan": cmd_scan(a[1], a[2], *a[3:6])
    elif c == "bars": cmd_bars(a[1])
    elif c == "frame": cmd_frame(a[1], a[2:])
    elif c == "check": cmd_check(a[1])
    elif c == "render":
        pv = a[a.index("--preview") + 1] if "--preview" in a else None
        cmd_render(a[1], pv)
    else: print(__doc__)
