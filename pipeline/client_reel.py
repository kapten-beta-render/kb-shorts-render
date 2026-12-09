#!/usr/bin/env python3
"""Client raw -> vertical 1080x1920 reel.

Reads a spec JSON, normalises any phone footage to 1080x1920, burns Arabic
captions rendered by headless Chrome (correct Kufi shaping), joins the beats
with short crossfades, appends the price end card and normalises the audio.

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
CHROME = os.environ.get("CHROME_BIN", "google-chrome")

CAPTION_TPL = """<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:'Kufi';src:url('file://{font}') format('truetype');font-weight:100 900}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:1080px;height:1920px;background:transparent;font-family:'Kufi',sans-serif;direction:rtl}}
.cap{{position:absolute;left:60px;right:60px;bottom:{bottom}px;text-align:center;
  color:#FFFFFF;font-size:{size}px;font-weight:900;line-height:1.28;
  text-shadow:0 6px 26px rgba(0,0,0,.85),0 2px 6px rgba(0,0,0,.7)}}
.cap em{{font-style:normal;color:#FFC24D}}
</style></head><body><div class="cap">{text}</div></body></html>"""


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw)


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


def render_caption(text, out_png, size=60, bottom=330):
    """Render one Arabic caption to a transparent PNG with Pillow + raqm."""
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT, size)
    # wrap on spaces to fit the safe width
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
            d.text((x + dx, y + dy), ln, font=font, fill=(0, 0, 0, 215),
                   direction="rtl", features=["kern"])
        d.text((x, y), ln, font=font, fill=(255, 255, 255, 255), direction="rtl")
        y += lh
    img.save(out_png)
    return out_png


def cover_crop_filter(pos):
    """Scale to cover 1080x1920 then crop, honouring the per-clip position."""
    if pos in ("top", "bottom", "left", "right", "center") or pos is None:
        pos = pos or "center"
        x = {"left": "0", "right": "iw-1080", "center": "(iw-1080)/2"}.get(pos, "(iw-1080)/2")
        y = {"top": "0", "bottom": "ih-1920", "center": "(ih-1920)/2"}.get(pos, "(ih-1920)/2")
    else:
        px, py = [int(v) for v in str(pos).split(",")]
        x, y = str(px), str(py)
    return ("scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop=1080:1920:{x}:{y},setsar=1")


def build_segment(clip, workdir, idx, spec):
    info = probe(clip["file"])
    start = float(clip.get("in", 0.0))
    dur = float(clip.get("out", info["dur"])) - start
    if dur <= 0.2:
        raise SystemExit(f"clip {clip['file']}: out must be after in")
    # rotation from phone metadata
    rot = f",transpose={{{-90: '2', 90: '1', 180: '2,transpose=2'}.get(info['rot'], '')}}" \
        if info["rot"] in (-90, 90, 180) else ""
    vf = ["setpts=PTS-STARTPTS",
          "fps=60", f"scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos"]
    # cover crop on the already-scaled frame
    pos = clip.get("pos", "center")
    if pos in ("top", "bottom", "left", "right", "center"):
        x = {"left": "0", "right": "iw-1080"}.get(pos, "(iw-1080)/2")
        y = {"top": "0", "bottom": "ih-1920"}.get(pos, "(ih-1920)/2")
    else:
        px, py = [int(v) for v in str(pos).split(",")]
        x, y = str(px), str(py)
    vf.append(f"crop=1080:1920:{x}:{y}")
    vf += ["setsar=1", "format=yuv420p"]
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
        ["-map", "0:a?", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
         "-pix_fmt", "yuv420p", "-r", str(FPS),
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out])
    real = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                      "-of", "csv=p=0", out]).stdout.strip())
    return out, real, info


def main():
    spec_path, out_path = sys.argv[1], sys.argv[2]
    with open(spec_path, encoding="utf-8") as f:
        spec = json.load(f)
    workdir = tempfile.mkdtemp(prefix="clientreel-")
    segs = []
    for i, clip in enumerate(spec["clips"]):
        seg, dur, info = build_segment(clip, workdir, i, spec)
        segs.append((seg, dur))
        print(f"beat {i}: {os.path.basename(clip['file'])} {info['w']}x{info['h']} "
              f"{info['fps']:.0f}fps rot={info['rot']} -> {dur:.2f}s", flush=True)

    card_dir = os.environ.get("CARD_DIR", "client")
    card_a = os.path.join(card_dir, "card_a.png")
    card_b = os.path.join(card_dir, "card_b.png")
    card_s = float(spec.get("card_seconds", 8.9))

    # ---- video graph: crossfade beats, then crossfade into the card ----
    inputs, parts = [], []
    for i, (seg, dur) in enumerate(segs):
        inputs += ["-i", seg]
        parts.append(f"[{i}:v]settb=1/60,setpts=PTS-STARTPTS[s{i}]")
    n = len(segs)
    cur = "s0"
    acc = segs[0][1]
    for i in range(1, n):
        lbl = f"x{i}"
        off = acc - XFADE
        parts.append(f"[{cur}][s{i}]xfade=transition=fade:duration={XFADE}:offset={off:.3f}[{lbl}]")
        acc = acc + segs[i][1] - XFADE
        cur = lbl
    # card: no-price still then price still, slow push, then crossfade in
    inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{card_s:.3f}", "-i", card_b]
    ci = n
    parts.append(f"[{ci}:v]fps=60,setsar=1,settb=1/60,"
                 f"zoompan=z='1+0.00007*on':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                 f"s=1080x1920:fps=60,format=yuv420p,trim=end_frame={int(round(card_s*FPS))}[card]")
    parts.append(f"[{cur}][card]xfade=transition=fade:duration={CARD_FADE}:"
                 f"offset={acc - CARD_FADE:.3f}[v]")
    total = acc + card_s - CARD_FADE

    # ---- audio: client voice or clip audio, normalised ----
    voice = spec.get("voice")
    if voice:
        inputs += ["-i", voice]
        parts.append(f"[{n+1}:a]loudnorm=I=-14:TP=-1.5:LRA=11,"
                     f"apad=whole_dur={total:.3f},atrim=0:{total:.3f}[a]")
    else:
        # concat the audio of every clip beat, then pad with silence
        for i, (seg, dur) in enumerate(segs):
            parts.append(f"[{i}:a]atrim=0:{dur:.3f},asetpts=PTS-STARTPTS[a{i}]")
        chain = "".join(f"[a{i}]" for i in range(n))
        parts.append(f"{chain}concat=n={n}:v=0:a=1,loudnorm=I=-14:TP=-1.5:LRA=11,"
                     f"apad=whole_dur={total:.3f},atrim=0:{total:.3f}[a]")

    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + inputs +
        ["-filter_complex", ";".join(parts), "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-x264-params", "aq-mode=3", "-pix_fmt", "yuv420p", "-r", str(FPS),
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
         "-movflags", "+faststart", "-t", f"{total:.3f}", out_path])
    print(f"total {total:.2f}s -> {out_path}", flush=True)
    shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    main()
