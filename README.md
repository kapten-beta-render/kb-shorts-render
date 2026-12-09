# kb-shorts-render

A CPU-only renderer for vertical "faceless" short videos: one flat 2D character drawn
with code, Arabic captions burned in, cuts on speech boundaries. No GPU, no stock
footage, no LLM call at render time. Pillow draws every frame, FFmpeg encodes.

This repo exists to measure what this pipeline costs on a GitHub Actions runner
compared with a single-core box.

## What it renders

- 1080x1920 (or `--scale 2` for 2160x3840), 30 fps, h264 High + AAC.
- A cartoon character built from primitives (no image assets): three arm poses, a
  mouth driven by the audio's energy envelope, blink and a slow bob.
- Captions in Noto Kufi Arabic Bold, auto-fitted to a max width so nothing clips,
  white with a heavy outline and selected words in yellow. Text is shaped by
  Pillow's raqm/HarfBuzz path (`direction="rtl"`), so Arabic joins and reads
  right-to-left. FFmpeg's own subtitle renderer (libass) is not used: builds
  without HarfBuzz render Arabic reversed and unjoined.
- Six shots, each with its own background and props, cut on the speech regions
  detected in the wav.

## Run it

```bash
pip install pillow          # needs a build with raqm (the wheels have it)
ffmpeg -version             # any recent build with libx264 + aac

python render.py --wav assets/vo-test-7s.wav --out out/short.mp4
python render.py --scale 2 --loop 12 --out out/long-4k.mp4
python render.py --stills 0.55,4.58 --out out/s.mp4   # PNG stills instead of video
```

Options: `--wav`, `--out`, `--scale`, `--fps`, `--loop`, `--watermark`, `--stills`.

The sample `assets/vo-test-7s.wav` is a synthetic tone sequence with speech-like
pauses, so the repo carries no real voice. Drop in any mono/stereo wav to render a
real line: caption timings are detected from it, and the caption text lives in
`SENTS` / `CAPS` in the script.

## GitHub Actions

`.github/workflows/render.yml` renders on every push to `main`, or on manual
dispatch with `scale`, `loop` and `watermark` inputs, and uploads the mp4 and
stills as the `short-mp4` artifact.

## Fonts

`assets/NotoKufiArabic-Bold.ttf` (SIL Open Font License, see `assets/OFL-Noto.txt`)
and `assets/DejaVuSans-Bold.ttf` (Bitstream Vera license, see
`assets/LICENSE-DejaVu.txt`) are bundled so the runner does not depend on system
fonts.
