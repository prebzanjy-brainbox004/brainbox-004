# UNIVERSAL AI HANDOFF — Anime YouTube Shorts Editor

**To any AI reading this (Claude, ChatGPT, Gemini, Copilot, a local model…):**
You are taking over an ongoing project. Read this whole file before doing anything. It tells you who the user is, the exact rules they set, the tool that does the editing (`AI_HANDOFF/shorts_engine.py`), and — most importantly — **how to choose and time shots** so the result is as good as the previous 12 videos. Then continue where the last session stopped (section 10).

---

## 1. The user and the job

- The user runs a YouTube Shorts channel of anime/cartoon **debates, "slander", glazes, lore and rankings**.
- For each video they send: **one voiceover mp3** (usually in their Downloads folder) + **several YouTube links** for footage.
- They expect a **finished, upload-ready vertical video + a thumbnail**, not instructions. They are not technical: answer plainly, keep them updated with **time estimates** ("about 15 minutes"), and tell them when something is missing (e.g. "none of the links show Vegeta, so I used Gogeta").
- They often ask "how long will it take?" — answer with a concrete estimate based on download sizes.

## 2. The user's rules (never break these)

1. **60 fps, 1080x1920.**
2. **No white flash / white fade at the start.** The first frame must be a strong, non-pale image. (The engine removes a flash from shot 1 automatically.)
3. **No "stamps"** — no big secondary colored text in the video (no "FRAUD", "WAFFLE", etc.). **Only captions.** Thumbnails *may* have big text.
4. **Captions** (built by the engine): Impact 118, UPPERCASE, ≤3 words and ≤15 characters per line, white with black outline, the spoken word turns **light blue #9BE7FF** and pops; **emphasis words** pop **red #FF3B3B** (use **gold #FFD400** for positive/"glaze" videos); lines pop in; never overlap; never cut off.
5. **Character sync:** cut to a character/move/place **on the exact word** where the voiceover names it.
6. **Clean footage:** no burned-in subtitles, channel watermarks, mascots/avatars, letterbox bars, black frames, white frames, or dissolves (two scenes blended) inside the crop.
7. **Correct names** in captions when the transcript mishears them (examples we fixed: "Toff"→Toph, "Aman"→Amon, "Kintaro"→Kentaro, "Rossensurekin"→Rasenshuriken, "tune force"→Toon Force, "foreskinned at"→"foreshadowed it").
8. Profanity in the voiceover has been left **uncensored** in captions (the user never asked to censor).
9. Make a **thumbnail** (1080x1920) for new videos.

## 3. Setup (any computer)

```
Python 3.10+
pip install faster-whisper yt-dlp yt-dlp-ejs
FFmpeg full build (with libass) on PATH     Windows: winget install Gyan.FFmpeg
Deno (yt-dlp uses it for YouTube)           Windows: winget install DenoLand.Deno
Font: Impact (Windows built-in; on Linux/mac install it or change captions.font in the plan)
```
**If YouTube says "This video is not available" or "format not available":** run `python -m pip install -U yt-dlp yt-dlp-ejs` first. The engine's `download` also retries with the android client automatically (lower quality). Skip absurdly long links (we skipped an 18-hour video) and tell the user.

## 4. The engine — `AI_HANDOFF/shorts_engine.py`

All editing is done by this one script. **You only write a plan (JSON).** Commands:

| Command | What it does |
|---|---|
| `python AI_HANDOFF/shorts_engine.py transcribe pN` | word-level transcript of `pN/narration.mp3` → `words.json` + `transcript.txt` (`word@seconds`) |
| `python AI_HANDOFF/shorts_engine.py info URL URL …` | duration + title of each link (decide what to download) |
| `python AI_HANDOFF/shorts_engine.py download pN URL URL …` | → `pN/src/clip1.mp4, clip2.mp4 …` in the given order (≤1080p) |
| `python AI_HANDOFF/shorts_engine.py bars pN` | detects letterbox/pillarbox; prints the **box** (picture area) per clip |
| `python AI_HANDOFF/shorts_engine.py scan pN K [start end step]` | contact sheet of clip K with timestamps → `pN/ref/sheet_clipK.jpg` |
| `python AI_HANDOFF/shorts_engine.py frame pN K sec K sec …` | big frames of specific moments → `pN/ref/frames.jpg` (verify a shot) |
| `python AI_HANDOFF/shorts_engine.py render pN/plan.json [--preview 15]` | renders the Short (preview = first N seconds only, fast test) |
| `python AI_HANDOFF/shorts_engine.py check OUTPUT.mp4` | contact sheet of the finished video every 2 s → `ref/check_….jpg` |

A complete real example plan: **`AI_HANDOFF/examples/luffy_king_of_bum.plan.json`** (46 shots, the last video). Copy it as your starting point.

## 5. Step-by-step workflow for a new Short

1. Make the folder `pN` (next number; last used is p12). Copy the voiceover to `pN/narration.mp3`.
2. `transcribe pN` → read `transcript.txt`. Split it into **phrases** and note every **named character, move, place, show, number, emotion**. Note misheard names.
3. `info` all links → `download` them (long compilations: 720p is enough). Tell the user the time estimate.
4. `bars pN` → put each clip's box in `plan.sources` when it is not the full frame.
5. `scan` every clip (long videos: step 15–45 s first, then dense scans of useful ranges with step 1–3 s). **Look at the sheets** and write down: which timestamps show which character/scene, and which ranges have subtitles/watermarks/mascots/bars.
6. Write `pN/plan.json` (section 7). One shot per beat, timed to the words.
7. `render --preview 15` to test, then full `render` (long videos take 5–15 min; run in the background if your tool times out).
8. `check` the output, **look at every frame**: wrong character? subtitle visible? white/black frame? character cut off by the crop? caption off-screen? Fix the plan and re-render. Repeat until clean.
9. Make the thumbnail (section 8). Tell the user what is where, what you fixed, and anything missing.

## 6. THE CRAFT — how to pick and time shots (this is what makes it good)

**Timing**
- A shot starts at the **start time of the word** it illustrates (from `words.json`). Names → cut exactly on the name.
- Normal cuts every **0.8–2.0 s**; fast montages **0.5–0.7 s** per shot (e.g. "20 episodes of perfection"); emotional/quiet lines **1.5–2.5 s**.
- Never leave one shot over ~3 s unless it is a deliberate hold.

**What to show**
- Literal first: if the line says "Toph's arrival", show Toph; "Mr. Smoothie logo", show the sign; "pad out the runtime", show a plate of green beans. Specific beats generic.
- Every named character must be **clearly recognisable** (close-up or clear medium shot). If the crop cuts them off, shift it with `xb` or use `fit`.
- If no footage exists, use the closest stand-in and **tell the user** (e.g. Gogeta for Vegeta, comic pages for "in the comic").
- Avoid repeating the same shot within ~5 s; reuse a character from a different moment instead.

**Effects by meaning** (fields in the plan)
- `punch` (zoom snap) + `shake` + `flash` + a **bass hit** on impact words: hits, explosions, "destroyed", names of power-ups, rank announcements.
- `glitch` on tech/shock/"erased"/"overload" lines.
- `grade`: `red` violence/rage; `cold` death, loss, bad seasons, loneliness; `warm` praise, family, hope, the hopeful ending; `default` otherwise.
- `black: true` shot (0.5–1.2 s) on words like "gone", "silent", "ends right there", or a beat before a #1 reveal.
- `fit: true` for wide shots (groups, title cards, comic pages, logos) — shows the whole frame over a blurred copy.
- `image` for inserting a picture the user attached (meme/fan art) — time it for **comedy**: on the exact word it jokes about.
- **Whooshes** on fast scene changes, ~6–13 per video; **bass hits** on the 6–11 biggest beats. Fewer effects for calm/emotional scripts.
- Hook: shot 1 = the strongest, most recognisable image, **no white flash**.
- Ending (call to action): a calm, clean character close-up.

**Video types we've made**
- *Slander/roast*: red emphasis, shakes, comedic picture inserts, stand-in shots for the targets.
- *Glaze/praise*: gold emphasis words, warm grade on praise.
- *Lore/dark*: cold grade, slow cuts, black cuts on loss words.
- *Ranking*: see `AI_HANDOFF/Ranking_Short_Template.json` — cut on "number X" with flash+punch+whoosh+bass, cold grade for low ranks, warm for top ranks, black beat before #1.

**Verification checklist** (do it every time)
- [ ] Shot 1 is not white/pale and has no flash
- [ ] Every named character appears on their name
- [ ] No subtitles/watermarks/mascots/bars/black or white frames (except intended black cuts)
- [ ] No shot runs past the end of its source clip (check `at + duration < clip length`)
- [ ] Captions spelled right, inside the screen, not overlapping
- [ ] 60 fps, 1080x1920, duration = voiceover

## 7. PLAN FORMAT (`plan.json`)

Paths are relative to the plan file. Put the plan inside `pN/` and use `"project_dir": "."`.

```json
{
  "title": "Short title",
  "project_dir": ".",
  "narration": "narration.mp3",
  "words": "words.json",
  "output": "../My_Video_Short.mp4",
  "fps": 60,
  "ambient": "../studio/ambient.mp3",
  "ambient_volume": 0.18,
  "progress_bar": true,
  "sources": {
    "1": {"file": "src/clip1.mp4", "url": "https://youtu.be/...", "contains": "what it is + warnings"},
    "3": {"file": "src/clip3.mp4", "box": [0, 0, 1920, 925], "contains": "subtitles at bottom -> box cuts them"}
  },
  "captions": {
    "font": "Impact", "size": 118, "y": 1290, "words_per_line": 3, "max_chars": 15,
    "highlight": "#9BE7FF", "emphasis_color": "#FF3B3B",
    "emphasis_words": ["fraud", "bum", "destroyed"],
    "fix": {"toff's": "Toph's", "aman": "Amon"},
    "replace_sequences": [[["foreskinned", "at"], ["foreshadowed", "it"]]]
  },
  "bass_hits": [2.46, 7.4],
  "whooshes": [1.16, 11.92],
  "shots": [
    {"t": 0.00, "src": "3", "at": 1260.0, "push": 0.14, "punch": true, "note": "hook: Luffy"},
    {"t": 2.46, "src": "6", "at": 4.5, "punch": true, "shake": true, "note": "King of Bum"},
    {"t": 7.40, "src": "2", "at": 66.0, "flash": true, "glitch": true},
    {"t": 37.86, "src": "3", "at": 915.0, "grade": "cold"},
    {"t": 42.0, "src": "5", "at": 5820.0, "fit": true, "inset": 0.075, "grade": "warm"},
    {"t": 59.00, "black": true, "note": "went silent"},
    {"t": 16.5, "image": "img/1.jpg", "note": "meme insert on 'Panda'"}
  ]
}
```

**Shot fields**
| Field | Meaning |
|---|---|
| `t` | start time in the voiceover (seconds). A shot lasts until the next shot's `t`. |
| `src` / `at` | source id and the second in that source where the shot begins |
| `push` | slow zoom amount over the shot (0.06 calm … 0.28 dramatic hold). Default 0.12 |
| `punch` | fast zoom snap at the start |
| `shake` | camera shake (decays) |
| `flash` | white flash in (never on shot 1) |
| `glitch` | RGB split + noise |
| `grade` | `default` / `red` / `warm` / `cold` |
| `xb` | horizontal crop position 0 (left) … 1 (right), default 0.5 |
| `zoom` | base zoom (e.g. 1.25 to crop away thin bars or edges) |
| `box` | `[x, y, w, h]` picture area for this shot (overrides the source box) |
| `fit` (+ `inset` 0–0.1) | whole frame over blur (wide shots, title cards, comic pages); inset trims borders |
| `black` | pure black frame |
| `image` | picture file (relative to project_dir) inserted full-screen over a blurred copy |
| `note` | free text, printed while rendering |

## 8. Thumbnail recipe

1080x1920 PNG, big Impact text with black outline at the top (white line + one yellow `#FFD400` line), one or two large, clean, expressive character frames. For rankings: a 2x4 grid with `#8 … #1` and the `#1` cell framed in gold. Grab frames with `ffmpeg -ss SEC -i clip.mp4 -frames:v 1 …`, compose with `ffmpeg -filter_complex` (`hstack`/`vstack`/`overlay`/`drawtext`). Examples: `Avatar_Seasons_Ranked_Thumbnail.png`, `Luffy_King_Of_Bum_Thumbnail.png`.

## 9. If you cannot run code (chat-only AI)

Do not pretend to render. Instead:
1. Ask the user for the transcript with timestamps, or work from the plain script.
2. Produce a **complete `plan.json`** using your best knowledge of the source videos, and tell the user to run, on a PC:
   `python AI_HANDOFF/shorts_engine.py download pN <links>` → `transcribe pN` → `render pN/plan.json`.
3. Be honest that without seeing the frames your `at` timestamps are estimates.
(Phone-only alternative: `AI_HANDOFF/Short_Edit_Template.json` has a CapCut/VN mapping.)

## 10. Current state (where we stopped — 2026-11-28)

| Folder | Video (in project root) | Notes |
|---|---|---|
| root + `studio/` | Broly_vs_Jiren_Short_v4.mp4 | first video; `studio/` = Caption Studio web app ("Start Caption Studio.bat") + `ambient.mp3` |
| p2 | Shadow_Clone_Short.mp4 | |
| p3 | Naruto_vs_Luffy_Short.mp4 | first 60 fps |
| p4 | Rex_vs_IronMan_Short.mp4 | VS split-screen hook |
| p5 | Kashimo_Slander_Short.mp4 | picture inserts (+stamps, later banned) |
| p6 | ATLA_Season2_Short.mp4 | gold emphasis |
| p7 | Berserk_Manga_Short.mp4 | mood-matched, warm grade, fit mode |
| p8 | Invincible_Show_Short.mp4 | no stamps from here on |
| p9 | AlienX_Dark_Lore_Short.mp4 | cold grade |
| p10 | Pantheon_Upload_Short.mp4 | no white start from here on; black cuts |
| p11 | Avatar_Seasons_Ranked_Short.mp4 + _Thumbnail.png | 2:07 ranking |
| p12 | Luffy_King_Of_Bum_Short.mp4 + _Thumbnail.png | **latest**; its plan is `AI_HANDOFF/examples/luffy_king_of_bum.plan.json` |

Older folders (p2–p12) also contain the original per-video `make.py` scripts the engine was built from. The user decided **not** to redo old videos or make their thumbnails. **Next step: wait for the next voiceover + links and make the next Short in `p13`.**

Everything for handing over lives in `AI_HANDOFF/`: this guide, `PROJECT_HANDOFF.md` (shorter Claude handoff), `shorts_engine.py`, `examples/`, `Short_Edit_Template.json` (general style), `Ranking_Short_Template.json` (rankings).

## 11. Moving computers

Copy the whole `aNIIME VIDEO EDITOR` folder (the `pN/src/` clip folders are big and optional — re-download from the links in each plan/notes). Install section 3. Open your AI in the folder and say: **"Read AI_HANDOFF/AI_HANDOFF_UNIVERSAL.md and continue."**
