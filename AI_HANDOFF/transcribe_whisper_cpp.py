#!/usr/bin/env python3
"""Transcribe narration.mp3 using whisper.cpp and produce words.json + transcript.txt."""
import json, os, subprocess, sys, tempfile

WHISPER_CLI = os.path.expanduser("~/whisper.cpp/build/bin/whisper-cli")
WHISPER_MODEL = os.path.expanduser("~/whisper.cpp/models/ggml-base.en.bin")

def transcribe(pdir):
    audio = os.path.join(pdir, "narration.mp3")
    if not os.path.exists(audio):
        raise SystemExit(f"Not found: {audio}")

    wav = os.path.join(pdir, "narration_16k.wav")
    subprocess.run(["ffmpeg", "-y", "-i", audio, "-ar", "16000", "-ac", "1", "-f", "wav", wav],
                   capture_output=True, check=True)

    out_base = os.path.join(pdir, "whisper_out")
    subprocess.run([WHISPER_CLI, "-m", WHISPER_MODEL,
                    "-f", wav,
                    "-ml", "1",          # one word per segment = word timestamps
                    "-oj",               # JSON output
                    "-ojf",              # full JSON (includes per-token timing)
                    "-of", out_base],
                   check=True)

    with open(out_base + ".json") as f:
        data = json.load(f)

    raw = []
    for seg in data.get("transcription", []):
        text = seg.get("text", "")
        if not text.strip():
            continue
        is_continuation = not text.startswith(" ")  # no leading space = sub-token
        start = seg["offsets"]["from"] / 1000.0
        end   = seg["offsets"]["to"]   / 1000.0
        raw.append((text.strip(), round(start, 2), round(end, 2), is_continuation))

    # merge continuation sub-tokens (e.g. "Tenn"+"yson" → "Tennison")
    words = []
    for text, start, end, is_cont in raw:
        if is_cont and words:
            words[-1][0] += text
            words[-1][2] = end
        else:
            words.append([text, start, end])

    json.dump(words, open(os.path.join(pdir, "words.json"), "w"))
    txt = " ".join(f"{w}@{s}" for w, s, e in words)
    open(os.path.join(pdir, "transcript.txt"), "w", encoding="utf-8").write(txt)

    os.remove(wav)
    print(f"{len(words)} words\n")
    print(txt)

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python transcribe_whisper_cpp.py <project_dir>")
    transcribe(sys.argv[1])
