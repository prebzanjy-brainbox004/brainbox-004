# Anime Shorts Editor — Project Handoff

Give this file to Claude (Claude Code) on any computer and say:
**"Read AI_HANDOFF/PROJECT_HANDOFF.md and continue making Shorts the same way."**

> **Newer, preferred workflow:** `AI_HANDOFF/shorts_engine.py` + a `plan.json` per video, fully documented in **AI_HANDOFF/AI_HANDOFF_UNIVERSAL.md** (works for any AI). The per-folder `make.py` method below still works.

---

## 1. What this project is

I (the channel owner) make anime/cartoon YouTube Shorts: debates, "slander", glazes, lore and rankings.
For every video I send Claude:
- a **voiceover mp3** (usually in my Downloads folder)
- **several YouTube links** to get the footage from

Claude downloads the clips, transcribes the voiceover, picks shots that match every line, and renders a finished vertical Short, plus a thumbnail.

## 2. My rules (apply to EVERY video)

| Rule | Detail |
|---|---|
| Frame rate | **60 fps**, 1080x1920 |
| Start | **No white flash/fade on the first shot.** First frame must not be pale/white. Open straight on a strong image. |
| Stamps | **No big secondary colored text** (e.g. "FRAUD", "WAFFLE") in the video. Only captions. |
| Captions | Impact 118, UPPERCASE, max 3 words / 15 characters per line, white with 9px black outline, the spoken word turns **light blue #9BE7FF** and pops; emphasis words pop **red #FF3B3B** (gold for positive/glaze videos); each line pops in; captions never overlap or touch the edges |
| Character sync | Cut to a character/move **exactly when the voiceover names it** |
| Clean footage | No burned-in subtitles, watermarks, channel mascots, letterbox bars, black/white frames or dissolves in the crop |
| Names | Fix misheard names in captions (e.g. Toph, Amon, Kentaro Miura, Rasenshuriken) |
| Thumbnail | Make a 1080x1920 thumbnail for new videos (big text is fine on thumbnails) |
| Profanity | Left uncensored in captions so far |

Effects used: slow push-in on every shot; on impact words a white flash (never on shot 1), zoom "punch", camera shake, bass hit; whooshes on fast cuts; glitch on tech/shock lines; **red** grade for violence, **cold** blue-grey for death/loss/bad things, **warm** for praise/hope; **pure black** cuts on words like "gone"/"silent"; **fit mode** (whole frame over a blurred copy) for wide shots, title cards and comic pages; thin light-blue progress bar at the top; ambient music at 18% under the voice.

## 3. Tools needed on the new computer

- Python 3.12 + `pip install faster-whisper yt-dlp yt-dlp-ejs`
- FFmpeg (full build, with libass) on PATH — e.g. `winget install Gyan.FFmpeg`
- Deno (yt-dlp uses it to solve YouTube challenges) — `winget install DenoLand.Deno`
- Windows fonts: Impact (built in)

**If YouTube links say "This video is not available":** update first — `python -m pip install -U yt-dlp yt-dlp-ejs`. As a fallback, add `--extractor-args "youtube:player_client=android"` (lower quality).

## 4. Folder layout

```
aNIIME VIDEO EDITOR/
  AI_HANDOFF/                 <- this file, the universal guide, the engine, templates, example plan
  studio/                     <- Caption Studio web app + ambient.mp3 (background music)
  p2 ... p12/                 <- one folder per Short
      narration.mp3, words.json, tr.py, make.py, src/ (downloaded clips), ref/ (contact sheets)
  *.mp4 / *_Thumbnail.png     <- finished videos in the root
```

The most up-to-date build script is **p12/make.py** — copy it for each new video.

## 5. How a new Short is made (workflow for Claude)

1. `mkdir pN/src pN/ref`; copy the voiceover to `pN/narration.mp3`.
2. Transcribe: copy `p12/tr.py` to `pN/tr.py` (change the folder name), run it → `words.json` (word timestamps). Print every word with its time.
3. Check each link's length (`yt-dlp --skip-download --print "%(duration)s %(title)s"`). Skip absurdly long ones (e.g. 18 hours). Download with `-f "bv*[height<=1080][ext=mp4]+ba/..."` (720p for hour-long compilations), in the background.
4. Detect letterbox bars: `ffmpeg ... -vf cropdetect`.
5. Scan footage: `python sheet.py clipK start end step cols name` (copy from p11) → contact sheets in `ref/`. Look at them, note the timestamps for each character/scene, and check doubtful frames up close.
6. Copy `p12/make.py` to `pN/make.py`. Edit:
   - `P = ROOT + "/pN"`, `BOX` (picture area per clip, e.g. to cut letterbox/subtitles)
   - `SHOTS` = list of `(start_time, clip, source_second, options)` timed to the words
   - `KEYS` (red emphasis words), `BOOMS`/`WHOOSH` times, `FIX` (name corrections), output filename
   - Shot options: `k` push-in, `punch`, `shake`, `flash` (not on shot 1), `glitch`, `red`/`warm`/`cold`, `xb` crop bias 0–1, `z` base zoom (cuts edges/bars), `fit`, `box=(x,y,w,h)`, `black`, `meme` (image insert from pN/img)
7. Run `python make.py` (in the background for long videos), then make a contact sheet of the output, spot-check frames, fix bad shots, re-render.
8. Make a thumbnail (see the Avatar ranking and Luffy thumbnails for the style).

## 6. Videos finished so far

| Folder | Video | Notes |
|---|---|---|
| (root/studio) | Broly_vs_Jiren_Short(_v2/_v3/_v4).mp4 | first video; Caption Studio app in `studio/` (run "Start Caption Studio.bat") |
| p2 | Shadow_Clone_Short.mp4 | Naruto shadow clones |
| p3 | Naruto_vs_Luffy_Short.mp4 | first 60fps |
| p4 | Rex_vs_IronMan_Short.mp4 | VS split-screen hook |
| p5 | Kashimo_Slander_Short.mp4 | meme picture inserts + stamps (stamps later banned) |
| p6 | ATLA_Season2_Short.mp4 | gold emphasis (glaze) |
| p7 | Berserk_Manga_Short.mp4 | mood-matched, warm grade, fit mode |
| p8 | Invincible_Show_Short.mp4 | first with no stamps |
| p9 | AlienX_Dark_Lore_Short.mp4 | cold grade |
| p10 | Pantheon_Upload_Short.mp4 | first with no white start; pure-black cuts |
| p11 | Avatar_Seasons_Ranked_Short.mp4 + Avatar_Seasons_Ranked_Thumbnail.png | 2:07 ranking; Ranking_Short_Template.json |
| p12 | Luffy_King_Of_Bum_Short.mp4 + Luffy_King_Of_Bum_Thumbnail.png | latest |

Earlier videos (before p10) still begin with a white flash; I chose not to redo them or make their thumbnails.

## 7. Moving to another computer

Copy the whole `aNIIME VIDEO EDITOR` folder (the `src/` clip folders are large and can be skipped — Claude can re-download from the links). Install the tools in section 3. Then open Claude Code in that folder and say: *"Read AI_HANDOFF/PROJECT_HANDOFF.md and continue."*
