# StoryFrames — generative-layout storybuilder in FASTHTMX.
# One file. Views/pages are "keyframes in a movie": a story is an ordered
# sequence of scenes; each scene is a procedural layout (golden / grid / radial)
# seeded so it is reproducible and shareable. No AI, no DB — algorithms + state.

import math, random, os
from fasthtml.common import *

# ---------------------------------------------------------------------------
# Canvas + design tokens
# ---------------------------------------------------------------------------
W, H = 960, 540  # 16:9 generative canvas

PALETTES = [
    ("carbon", "#FF5A1F", "#0E0F12", "#F4F1EA"),
    ("ocean",  "#2E6BFF", "#06122B", "#EAF2FF"),
    ("moss",   "#3FAE5A", "#0C1A10", "#EAF6EC"),
    ("sunset", "#E8436A", "#1A0A14", "#FDECEF"),
    ("violet", "#8B5CF6", "#100A24", "#F1ECFE"),
    ("amber",  "#E6A200", "#1A1200", "#FBF3DC"),
    ("mono",   "#999999", "#101010", "#F2F2F2"),
]

# ---------------------------------------------------------------------------
# Generative layout engine — pure functions of (seed, algorithm, blocks, palette)
# ---------------------------------------------------------------------------
def _rng(seed): return random.Random(seed)

def _golden_split(r, depth, cells, rnd):
    phi = 1.6180339887
    if depth <= 0 or r[2] < 170 or r[3] < 170:
        cells.append(r); return
    if r[2] >= r[3]:
        w1 = round(r[2] / phi)
        _golden_split((r[0], r[1], w1, r[3]), depth - 1, cells, rnd)
        _golden_split((r[0] + w1, r[1], r[2] - w1, r[3]), depth - 1, cells, rnd)
    else:
        h1 = round(r[3] / phi)
        _golden_split((r[0], r[1], r[2], h1), depth - 1, cells, rnd)
        _golden_split((r[0], r[1] + h1, r[2], r[3] - h1), depth - 1, cells, rnd)

def _grid(r, depth, cells, rnd):
    cols, rows = rnd.choice([2, 3, 4]), rnd.choice([2, 3])
    cw, ch = r[2] / cols, r[3] / rows
    order = [(c, rr) for rr in range(rows) for c in range(cols)]
    rnd.shuffle(order)
    for c, rr in order:
        cells.append((round(r[0] + c * cw), round(r[1] + rr * ch), round(cw), round(ch)))

def _radial(r, depth, cells, rnd):
    cx, cy = r[0] + r[2] / 2, r[1] + r[3] / 2
    n = rnd.randint(4, 7)
    for i in range(n):
        ang = (2 * math.pi * i) / n + rnd.uniform(-0.25, 0.25)
        rad = min(r[2], r[3]) * rnd.uniform(0.16, 0.30)
        cells.append((round(cx + math.cos(ang) * rad * 1.7 - rad / 2),
                      round(cy + math.sin(ang) * rad * 1.3 - rad / 2),
                      round(rad), round(rad)))
    cells.append((round(cx - 150), round(cy - 90), 300, 180))

def layout(algorithm, blocks, seed):
    rnd = _rng(seed)
    cells = []
    root = (0, 0, W, H)
    {"golden": _golden_split, "grid": _grid, "radial": _radial}[algorithm](root, 3, cells, rnd)
    return [{"x": x, "y": y, "w": w, "h": h, "block": blocks[i % len(blocks)]}
            for i, (x, y, w, h) in enumerate(cells)]

def palette(name):
    for n, a, b, i in PALETTES:
        if n == name: return {"accent": a, "bg": b, "ink": i}
    return {"accent": "#FF5A1F", "bg": "#0E0F12", "ink": "#F4F1EA"}

# ---------------------------------------------------------------------------
# Block rendering — each cell is a positioned surface; type decides the mark
# ---------------------------------------------------------------------------
def render_block(cell, pal):
    b, accent, ink, s = cell["block"], pal["accent"], pal["ink"], cell["block"].get("text", "")
    t = b.get("type", "heading")
    if t == "heading":
        el = Div(s, style=f"font-size:46px;color:{ink};line-height:1.05;letter-spacing:-0.01em;")
    elif t == "small":
        el = Div(s.upper(), style=f"font-size:13px;letter-spacing:0.18em;color:{ink};opacity:0.85;")
    elif t == "body":
        el = Div(s, style=f"font-size:15px;color:{ink};opacity:0.82;line-height:1.5;max-width:52ch;")
    elif t == "quote":
        parts = s.split("::")
        text, cite = parts[0].strip(), parts[1].strip() if len(parts) > 1 else ""
        el = Div(Div("“", style=f"font-size:56px;color:{accent};line-height:0.9;"),
                 Div(text, style=f"font-size:28px;color:{ink};line-height:1.25;margin-top:6px;"),
                 *( [Div(f"— {cite}", style=f"margin-top:10px;color:{accent};font-size:13px;")] if cite else [] ))
    elif t == "label":
        el = Div(s.upper(), style=f"font-size:10px;letter-spacing:0.2em;color:{accent};font-family:monospace;")
    elif t == "stat":
        parts = s.split("::")
        num, lbl = parts[0].strip(), parts[1].strip() if len(parts) > 1 else ""
        el = Div(Div(num, style=f"font-size:58px;color:{accent};line-height:1;"),
                 *( [Div(lbl, style=f"font-size:12px;color:{ink};opacity:0.7;margin-top:6px;")] if lbl else [] ))
    elif t == "image":
        el = Div("▢", style=f"font-size:40px;color:{accent};opacity:0.5;display:flex;align-items:center;justify-content:center;")
    else:
        el = Div(s, style=f"font-size:40px;color:{ink};")
    return Div(el, style=(f"position:absolute;left:{cell['x']}px;top:{cell['y']}px;"
                          f"width:{cell['w']}px;height:{cell['h']}px;padding:24px;"
                          f"box-sizing:border-box;overflow:hidden;"))

def render_scene(scene):
    pal = palette(scene["palette"])
    cells = layout(scene["algorithm"], scene["blocks"], scene["seed"])
    canvas = Div(*[render_block(c, pal) for c in cells],
                 style=(f"position:relative;width:{W}px;height:{H}px;background:{pal['bg']};"
                        f"border-radius:14px;overflow:hidden;"))
    cap = Div(scene.get("caption", ""),
              style=f"margin-top:14px;color:{pal['ink']};opacity:0.6;font-size:13px;font-family:monospace;")
    return Div(canvas, cap)

# ---------------------------------------------------------------------------
# In-memory store + demo story
# ---------------------------------------------------------------------------
STORIES = {}

def _id(): return str(random.randint(10_000_000, 99_999_999))

def demo_scene(algorithm, seed, pal, caption, blocks):
    return {"algorithm": algorithm, "seed": seed, "palette": pal,
            "caption": caption, "blocks": blocks}

STORIES["demo"] = {"id": "demo", "title": "Origin — a StoryFrames demo",
                   "author": "StoryFrames", "created": "now",
    "scenes": [
        demo_scene("golden", 101, "carbon", "I. Origin — a single idea, split by the golden ratio.", [
            {"type": "heading", "text": "Every story\nis a shape."},
            {"type": "small", "text": "A generative layout engine"},
            {"type": "body", "text": "We don't design pages. We grow them — from a seed, an algorithm, and a handful of blocks. Each scene is a keyframe. Each story, a filmstrip."},
            {"type": "label", "text": "seed 101 · golden"},
        ]),
        demo_scene("grid", 202, "ocean", "II. Structure — the grid imposes order, then breaks it.", [
            {"type": "small", "text": "Grid"},
            {"type": "heading", "text": "Constraint\nis a\ncreative\nact."},
            {"type": "body", "text": "A grid is a promise. Break it on purpose."},
            {"type": "stat", "text": "37 :: layouts from one seed"},
            {"type": "label", "text": "seed 202 · grid"},
        ]),
        demo_scene("radial", 303, "sunset", "III. Radial — ideas orbit a center of gravity.", [
            {"type": "heading", "text": "Pull\ntoward\ncenter."},
            {"type": "quote", "text": "The best compositions feel inevitable, not arranged.::"},
            {"type": "small", "text": "Radial field"},
            {"type": "body", "text": "Scatter, then anchor. The eye needs somewhere to land."},
            {"type": "label", "text": "seed 303 · radial"},
        ]),
        demo_scene("golden", 404, "violet", "IV. Return — the spiral closes where it began.", [
            {"type": "heading", "text": "The end\nis the\nbeginning."},
            {"type": "body", "text": "Save your story. Share the link. The seed reproduces the whole thing — no assets, no database. Just math."},
            {"type": "stat", "text": "∞ :: reproducible"},
            {"type": "label", "text": "seed 404 · golden"},
        ]),
    ]}

# ---------------------------------------------------------------------------
# FASTHTMX app
# ---------------------------------------------------------------------------
CSS = """
body{font-family:system-ui,-apple-system,sans-serif;background:#0a0a0b;color:#ededed;margin:0;}
.wrap{max-width:1100px;margin:0 auto;padding:32px 24px;}
.topbar{display:flex;align-items:center;justify-content:space-between;margin-bottom:28px;gap:12px;}
.brand{font-family:monospace;font-size:13px;letter-spacing:0.22em;text-transform:uppercase;opacity:0.9;}
.btn{display:inline-block;padding:9px 16px;border:1px solid #2a2a2e;border-radius:8px;color:#ededed;text-decoration:none;font-size:13px;font-family:monospace;transition:all .15s;background:transparent;cursor:pointer;}
.btn:hover{border-color:#555;transform:translateY(-1px);}
.btn-accent{background:#FF5A1F;border-color:#FF5A1F;color:#fff;}
h1{font-weight:400;font-size:46px;line-height:1.06;margin:0 0 6px;letter-spacing:-0.01em;}
.sub{color:#8a8a93;font-size:14px;font-family:monospace;margin-bottom:32px;}
.film{display:flex;gap:14px;overflow-x:auto;padding:12px 0 24px;scroll-snap-type:x mandatory;}
.thumb{scroll-snap-align:start;flex:0 0 auto;width:200px;border-radius:10px;overflow:hidden;border:1px solid #1d1d21;transition:transform .15s;position:relative;text-decoration:none;color:inherit;display:block;}
.thumb:hover{transform:translateY(-3px);border-color:#333;}
.thumb canvas{width:100%;display:block;}
.thumb .meta{padding:8px 10px;font-size:11px;font-family:monospace;color:#8a8a93;background:#0e0e10;}
.thumb .num{color:#ededed;}
.player{position:relative;}
.controls{display:flex;gap:10px;align-items:center;margin-top:18px;}
.count{font-family:monospace;font-size:13px;color:#8a8a93;min-width:56px;text-align:center;}
.stage-wrap{display:flex;justify-content:center;}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:28px;}
@media(max-width:820px){.grid2{grid-template-columns:1fr;}h1{font-size:34px;}}
"""

app, rt = fast_app(hdrs=(
    Script(src="https://unpkg.com/htmx.org@2.0.4"),
    Style(CSS),
), pico=False)

def _row(*kids): return Div(*kids, style="display:flex;gap:12px;flex-wrap:wrap;margin-top:12px;")

def _thumb(scene, idx, sid, active=False):
    pal = palette(scene["palette"])
    cells = layout(scene["algorithm"], scene["blocks"], scene["seed"])
    cv = Div(*[Div(style=(f"position:absolute;left:{c['x']*200/W}px;top:{c['y']*200/H}px;"
                             f"width:{c['w']*200/W}px;height:{c['h']*200/H}px;"
                             f"background:{pal['accent']}{'22' if c['block']['type'] in ('body','label','small') else 'b0'};"
                             f"outline:1px solid {pal['bg']};"))
                 for c in cells[:6]],
             style=f"position:relative;width:200px;height:112px;background:{pal['bg']};")
    first = scene["blocks"][0].get("text", "") if scene["blocks"] else ""
    return A(cv, Div(Div(f"{idx+1}. {first[:20]}…" if first else f"Scene {idx+1}"),
                     Div(f"seed {scene['seed']} · {scene['algorithm']}", style="color:#555;font-size:10px;")),
               cls="thumb", hx_get=f"/story/{sid}/scene/{idx}", hx_target="#stage", hx_swap="innerHTML",
               style=("outline:2px solid #FF5A1F;outline-offset:2px;" if active else ""))

@rt("/")
def home():
    cards = []
    for sid, st in STORIES.items():
        cards.append(Div(H2(st["title"]),
            P(f"{len(st['scenes'])} scenes · by {st['author']}", cls="sub", style="margin-bottom:14px;"),
            Div(*[_thumb(s, i, sid) for i, s in enumerate(st["scenes"])], cls="film"),
            A("Open player →", href=f"/story/{sid}", cls="btn btn-accent", style="margin-top:18px;")))
    return (Title("StoryFrames"),
            Div(Div(Div("StoryFrames", cls="brand"),
                    A("+ New story", href="/new", cls="btn btn-accent"), cls="topbar"),
                Div(H1("Stories are shapes."),
                    P("Author scenes. Each one grows from a seed + an algorithm. Chain them into a story, play it back like a filmstrip.", cls="sub"),
                    *cards),
                cls="wrap"))

@rt("/new")
def new_story_form():
    topbar = Div(
        A("← Back", href="/", cls="brand"),
        Div("StoryFrames", cls="brand"),
        Span(cls="btn", style="visibility:hidden;"),
        cls="topbar",
    )
    form = Form(
        _row(
            Label("Title", Input(name="title", required=True, placeholder="e.g. The Shape of Water")),
            Label("Author", Input(name="author", value="anonymous")),
        ),
        Button("Create story →", cls="btn btn-accent", style="margin-top:16px;"),
        hx_post="/api/story", hx_swap="none",
    )
    body = Div(
        H1("Start a new story."),
        P("Give it a title. Scenes come next — you'll pick the algorithm, the seed, the blocks.", cls="sub"),
        form,
        cls="wrap",
    )
    return (Title("New story — StoryFrames"), Div(topbar, body))

@rt("/api/story")
def api_new_story(title: str, author: str = "anonymous"):
    sid = _id()
    STORIES[sid] = {"id": sid, "title": title, "author": author, "scenes": [], "created": "now"}
    return Response(status_code=200, headers={"HX-Location": f"/story/{sid}/edit"})

@rt("/story/{sid}")
def story_player(sid: str):
    st = STORIES.get(sid)
    if not st: return (Title("Not found"), Div(H1("No such story."), cls="wrap"))
    topbar = Div(
        A("← All stories", href="/", cls="btn"),
        Div("StoryFrames", cls="brand"),
        A("Edit →", href=f"/story/{sid}/edit", cls="btn btn-accent"),
        cls="topbar",
    )
    stage = Div(
        render_scene(st["scenes"][0]) if st["scenes"] else Div("No scenes yet.", cls="sub"),
        id="stage", cls="stage-wrap",
    )
    controls = Div(
        Button("◀ Prev", cls="btn", hx_get=f"/story/{sid}/scene/0", hx_target="#stage"),
        Div("1 / " + str(len(st["scenes"])), id="count", cls="count"),
        Button("Next ▶", cls="btn", hx_get=f"/story/{sid}/scene/0", hx_target="#stage"),
        cls="controls",
    )
    film = Div(
        *[_thumb(s, i, sid, active=(i == 0)) for i, s in enumerate(st["scenes"])],
        cls="film",
    )
    body = Div(
        H1(st["title"]),
        P(f"{len(st['scenes'])} scenes · by {st['author']}", cls="sub"),
        Div(stage, Div(controls, cls="player")),
        film,
        cls="wrap",
    )
    return (Title(f"{st['title']} — StoryFrames"), Div(topbar, body))

@rt("/story/{sid}/scene/{idx}")
def scene_partial(sid: str, idx: int):
    st = STORIES.get(sid)
    if not st or not (0 <= idx < len(st["scenes"])): return Div("—", cls="sub")
    scene, total = st["scenes"][idx], len(st["scenes"])
    return Div(Div(render_scene(scene), cls="stage-wrap"),
                Div(Button("◀ Prev", cls="btn", hx_get=f"/story/{sid}/scene/{(idx-1)%total}", hx_target="#stage"),
                    Div(f"{idx+1} / {total}", id="count", cls="count"),
                    Button("Next ▶", cls="btn", hx_get=f"/story/{sid}/scene/{(idx+1)%total}", hx_target="#stage"),
                    cls="controls"))

@rt("/story/{sid}/edit")
def story_editor(sid: str):
    st = STORIES.get(sid)
    if not st: return (Title("Not found"), Div(H1("No such story."), cls="wrap"))
    pal_opts = "\n".join(f'<option value="{n}">{n}</option>' for n, _, _, _ in PALETTES)
    algo_opts = "\n".join(f'<option value="{a}">{a}</option>' for a in ["golden", "grid", "radial"])
    topbar = Div(
        A("← Player", href=f"/story/{sid}", cls="btn"),
        Div("StoryFrames", cls="brand"),
        A("Open player →", href=f"/story/{sid}", cls="btn btn-accent"),
        cls="topbar",
    )
    blocks_table = Table(
        Thead(Tr(Th("type", style="text-align:left"), Th("text", style="text-align:left"))),
        Tbody(
            Tr(Td(Input(value="heading", name="bt", style="width:90px;")),
               Td(Textarea("Title here", name="bx", style="min-height:48px;"))),
            Tr(Td(Input(value="body", name="bt", style="width:90px;")),
               Td(Textarea("Body copy.", name="bx", style="min-height:48px;"))),
            Tr(Td(Input(value="label", name="bt", style="width:90px;")),
               Td(Textarea("seed · algo", name="bx", style="min-height:48px;"))),
        ),
        style="margin:14px 0;width:100%;",
    )
    new_scene_form = Form(
        _row(
            Label("Seed", Input(name="seed", type="number", value=str(random.randint(100, 999)))),
            Label("Algorithm", Select(NotStr(algo_opts), name="algorithm")),
            Label("Palette", Select(NotStr(pal_opts), name="palette")),
            Label("Caption", Input(name="caption", placeholder="Scene caption")),
        ),
        Div(blocks_table, style="overflow:hidden;"),
        Button("Add scene →", cls="btn btn-accent", style="margin-top:8px;"),
        hx_post=f"/api/story/{sid}/scene", hx_target="#scenelist", hx_swap="afterbegin",
    )
    new_col = Div(
        H1("New scene", style="font-size:24px;margin-bottom:12px;"),
        new_scene_form,
        style="flex:1;min-width:0;",
    )
    scene_cards = [
        Div(
            Div(render_scene(s), style="transform:scale(0.55);transform-origin:top left;"),
            Div(f"seed {s['seed']} · {s['algorithm']} · {s['palette']}",
                style="font-family:monospace;font-size:11px;color:#8a8a93;padding:6px 0 24px;"),
        )
        for s in st["scenes"]
    ]
    scenes_col = Div(
        H1("Scenes", style="font-size:24px;margin-bottom:12px;"),
        Div(*scene_cards, id="scenelist"),
        style="flex:1;min-width:0;",
    )
    body = Div(
        H1(st["title"]),
        P("Add a scene. Tweak the seed, swap the algorithm, rewrite the blocks. The canvas regenerates live.", cls="sub"),
        Div(new_col, scenes_col, cls="grid2"),
        cls="wrap",
    )
    return (Title(f"Edit — {st['title']}"), Div(topbar, body))

@rt("/api/story/{sid}/scene")
def api_add_scene(sid: str, seed: int, algorithm: str, palette: str, caption: str = "",
                  bt: list[str] = [], bx: list[str] = []):
    st = STORIES.get(sid)
    if not st: return Div("No such story")
    blocks = [{"type": t, "text": x} for t, x in zip(bt or [], bx or [])]
    if not blocks:
        blocks = [{"type": "heading", "text": "New scene"},
                  {"type": "label", "text": f"seed {seed} · {algorithm}"}]
    scene = demo_scene(algorithm, seed, palette, caption, blocks)
    st["scenes"].append(scene)
    return Div(Div(render_scene(scene), style="transform:scale(0.55);transform-origin:top left;"),
               Div(f"seed {scene['seed']} · {scene['algorithm']} · {scene['palette']}",
                   style="font-family:monospace;font-size:11px;color:#8a8a93;padding:6px 0 24px;"))

if __name__ == "__main__":
    serve()
