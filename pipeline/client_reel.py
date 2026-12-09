#!/usr/bin/env python3
"""Client raw -> vertical 1080x1920 reel.

Reads a spec JSON, normalises any phone footage to 1080x1920, burns Arabic
captions (Pillow + raqm, so the Kufi shapes join correctly), joins the beats
with short crossfades, appends the price end card and normalises the audio.

The assembly runs in passes (one crossfade per ffmpeg graph) so it also works
on a small runner instead of needing a big machine.

Usage: python3 pipeline/client_reel.py SPEC.json OUT.mp4
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

W, H, FPS = 1080, 1920, 60
XFADE = 0.40          # seconds of crossfade between beats
CARD_FADE = 0.80      # crossfade into the end card
FONT = os.environ.get("KUFI_FONT", "client/NotoKufiArabic.ttf")
PRESET = os.environ.get("PRESET", "medium")


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        sys.stderr.write("CMD FAILED: " + " ".join(cmd) + "\n")
        sys.stderr.write("STDERR:\n" + (r.stderr or "")[-4000:] + "\n")
        raise SystemExit(r.returncode)
    return r


def probe(path):
    out = run(["ffprobe", "-v", "error", "-print_format", "json",
               "-show_streams", "-show_format", path]).stdout
    d = json.loads(out)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    rot = 0
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd:
            rot = int(float(sd["rotation"]))
    if not rot:
        rot = int(float(v.get("tags", {}).get("rotate", 0) or 0))
    num, den = (v.get("avg_frame_rate") or "30/1").split("/")
    fps = float(num) / float(den) if float(den) else 30.0
    return {
        "w": int(v["width"]), "h": int(v["height"]), "rot": rot,
        "fps": fps, "dur": float(d["format"]["duration"]),
        "has_audio": any(s["codec_type"] == "audio" for s in d["streams"]),
    }


def dur_of(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                      "-of", "csv=p=0", path]).stdout.strip())


def render_caption(text, out_png, size=60, bottom=330):
    """Render one Arabic caption to a transparent PNG with Pillow + raqm."""
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT, size)
    max_w = W - 140
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if d.textlength(trial, font=font, direction="rtl") <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    lh = int(size * 1.30)
    y = H - bottom - lh * len(lines)
    for ln in lines:
        tw = d.textlength(ln, font=font, direction="rtl")
        x = (W - tw) / 2
        for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3), (2, 3), (-2, 3)):
            d.text((x + dx, y + dy), ln, font=font, fill=(0, 0, 0, 215), direction="rtl")
        d.text((x, y), ln, font=font, fill=(255, 255, 255, 255), direction="rtl")
        y += lh
    img.save(out_png)
    return out_png


def crop_xy(pos):
    if pos in ("top", "bottom", "left", "right", "center") or pos is None:
        pos = pos or "center"
        x = {"left": "0", "right": "iw-1080"}.get(pos, "(iw-1080)/2")
        y = {"top": "0", "bottom": "ih-1920"}.get(pos, "(ih-1920)/2")
        return x, y
    px, py = [int(v) for v in str(pos).split(",")]
    return str(px), str(py)


def build_segment(clip, workdir, idx):
    info = probe(clip["file"])
    start = float(clip.get("in", 0.0))
    dur = float(clip.get("out", info["dur"])) - start
    if dur <= 0.2:
        raise SystemExit(f"clip {clip['file']}: out must be after in")
    x, y = crop_xy(clip.get("pos", "center"))
    rot = {-90: "2", 90: "1", 180: "2,transpose=2"}.get(info["rot"])
    vf = []
    if rot:
        vf.append(f"transpose={rot}")
    vf += ["setpts=PTS-STARTPTS", "fps=60",
           "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos",
           f"crop=1080:1920:{x}:{y}", "setsar=1", "format=yuv420p"]
    inputs = ["-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", clip["file"]]
    filt = ",".join(vf)
    cap = clip.get("caption")
    if cap:
        png = render_caption(cap, os.path.join(workdir, f"cap{idx}.png"))
        inputs += ["-i", png]
        filt += (f"[v{idx}];[v{idx}][1:v]overlay=0:0:"
                 f"enable='between(t,0.12,{max(0.2, dur - 0.08):.3f})'[vout]")
        maps = ["-map", "[vout]"]
    else:
        filt += f"[v{idx}]"
        maps = ["-map", f"[v{idx}]"]
    out = os.path.join(workdir, f"seg{idx}.mp4")
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + inputs +
        ["-filter_complex", filt] + maps +
        ["-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
         "-pix_fmt", "yuv420p", "-r", str(FPS), out])
    return out, dur_of(out), info


def xfade_pair(a, b, out, offset, dur=XFADE):
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", a, "-i", b,
         "-filter_complex",
         "[0:v]settb=1/60,setpts=PTS-STARTPTS[v0];"
         "[1:v]settb=1/60,setpts=PTS-STARTPTS[v1];"
         f"[v0][v1]xfade=transition=fade:duration={dur}:offset={offset:.3f}[v]",
         "-map", "[v]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
         "-pix_fmt", "yuv420p", "-r", str(FPS), out])
    return out, dur_of(out)


def main():
    spec_path, out_path = sys.argv[1], sys.argv[2]
    with open(spec_path, encoding="utf-8") as f:
        spec = json.load(f)
    workdir = tempfile.mkdtemp(prefix="clientreel-")
    segs = []
    for i, clip in enumerate(spec["clips"]):
        seg, dur, info = build_segment(clip, workdir, i)
        segs.append((seg, dur))
        print(f"beat {i}: {os.path.basename(clip['file'])} {info['w']}x{info['h']} "
              f"{info['fps']:.0f}fps rot={info['rot']} -> {dur:.2f}s", flush=True)

    card_dir = os.environ.get("CARD_DIR", "client")
    card_b = os.path.join(card_dir, "card_b.png")
    card_s = float(spec.get("card_seconds", 8.9))

    # ---- pass 1: one crossfade per graph, beats first ----
    cur, curdur = segs[0]
    for i in range(1, len(segs)):
        cur, curdur = xfade_pair(cur, segs[i][0],
                                 os.path.join(workdir, f"mix{i}.mp4"),
                                 curdur - XFADE)

    # ---- pass 2: crossfade into the card, add the audio ----
    inputs = ["-i", cur, "-loop", "1", "-framerate", str(FPS),
              "-t", f"{card_s:.3f}", "-i", card_b]
    parts = ["[0:v]settb=1/60,setpts=PTS-STARTPTS[b]",
             f"[1:v]fps=60,setsar=1,settb=1/60,format=yuv420p,"
             f"trim=end_frame={int(round(card_s * FPS))}[card]",
             f"[b][card]xfade=transition=fade:duration={CARD_FADE}:"
             f"offset={curdur - CARD_FADE:.3f}[v]"]
    total = curdur + card_s - CARD_FADE

    voice = spec.get("voice")
    if voice:
        inputs += ["-i", voice]
        parts.append(f"[2:a]loudnorm=I=-14:TP=-1.5:LRA=11,"
                     f"apad=whole_dur={total:.3f},atrim=0:{total:.3f}[a]")
    else:
        n = len(segs)
        for i, clip in enumerate(spec["clips"]):
            start = float(clip.get("in", 0.0))
            d = segs[i][1]
            inputs += ["-ss", f"{start:.3f}", "-t", f"{d:.3f}", "-i", clip["file"]]
            parts.append(f"[{2 + i}:a]atrim=0:{d:.3f},asetpts=PTS-STARTPTS[a{i}]")
        chain = "".join(f"[a{i}]" for i in range(n))
        parts.append(f"{chain}concat=n={n}:v=0:a=1,loudnorm=I=-14:TP=-1.5:LRA=11,"
                     f"apad=whole_dur={total:.3f},atrim=0:{total:.3f}[a]")

    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + inputs +
        ["-filter_complex", ";".join(parts), "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-preset", PRESET, "-crf", "18",
         "-x264-params", "aq-mode=3", "-pix_fmt", "yuv420p", "-r", str(FPS),
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
         "-movflags", "+faststart", "-t", f"{total:.3f}", out_path])
    print(f"total {total:.2f}s -> {out_path}", flush=True)
    shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    main()
