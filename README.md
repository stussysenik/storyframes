# StoryFrames

Golden splits and seeded grids compose each storyboard frame.

**Reviewed 2026-11-27** · 2026-11-16 → 2026-11-16 · 1 commit

- **What it is** — A one-file FASTHTML app (`app.py`) that turns scenes into reproducible 16:9 layouts.
- **Focus** — Procedural layout for storybuilding without an LLM or database.
- **Learning outcome** — Edit a seed, swap an algorithm and watch a scene regenerate with shareable coordinates.
- **Innovation** — Layouts are pure functions of `(seed, algorithm, blocks)`; the same input always yields the same frames.
- **Build** — one-day build, 1 commit

## Screenshots / evidence

```text
$ python3 main.py
Hello from storyframes!
```

`main.py` is the only entry point that runs without optional dependencies.

## Run

```sh
uv sync
python3 main.py
```

## Details

- Three algorithms — golden-ratio split, shuffled grid, radial cluster — share one `layout()` signature.
- Seven palettes and typed blocks (heading, quote, stat, label, body, image) drive the canvas.
- `uv.lock` pins `python-fasthtml` from its Git repository; `serve()` starts the web surface.
