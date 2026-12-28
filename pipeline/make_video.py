#!/usr/bin/env python3
"""Pixel Lore short renderer: script JSON -> 1080x1920 MP4 (voice, pixel visuals, captions, chiptune)."""
import json, math, os, re, subprocess, sys, random
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "fonts", "PressStart2P.ttf")
TTS_DIR = "/tmp/claude-0/s/325685534986/scratchpad/tts"
W, H, S = 540, 960, 2          # render size, upscale factor -> 1080x1920
FPS = 30
SR = 24000

PALETTES = {
    "purple": ((24, 10, 48), (80, 20, 120), (255, 64, 200), (0, 255, 240)),
    "blue":   ((6, 14, 40), (20, 60, 140), (60, 180, 255), (255, 220, 0)),
    "green":  ((4, 24, 12), (16, 90, 40), (90, 255, 120), (255, 240, 80)),
    "red":    ((32, 6, 10), (120, 20, 30), (255, 80, 60), (255, 230, 120)),
    "orange": ((30, 14, 4), (130, 60, 10), (255, 150, 30), (120, 230, 255)),
}

SPRITES = {
    "controller": [
        "..XXXXXXXXXXXX..", ".XXXXXXXXXXXXXX.", "XX.XXXXXXXXX.X.X", "X...XXXXXXX.X.XX",
        "XX.XXXXXXXXX.X.X", "XXXXXXXXXXXXXXXX", ".XXXX......XXXX.", "..XX........XX.."],
    "cartridge": [
        "XXXXXXXXXXXX", "X..........X", "X.XXXXXXXX.X", "X.X......X.X", "X.X......X.X",
        "X.XXXXXXXX.X", "X..........X", "XXXXXXXXXXXX", ".X.X.X.X.X.X", ".X.X.X.X.X.X"],
    "coin": [
        "...XXXX...", ".XXXXXXXX.", "XXXX..XXXX", "XXX.XX.XXX", "XXX.XX.XXX",
        "XXX.XX.XXX", "XXX.XX.XXX", "XXXX..XXXX", ".XXXXXXXX.", "...XXXX..."],
    "heart": [
        ".XX...XX.", "XXXX.XXXX", "XXXXXXXXX", "XXXXXXXXX", ".XXXXXXX.", "..XXXXX..", "...XXX...", "....X...."],
    "star": [
        "....X....", "....X....", "...XXX...", "XXXXXXXXX", ".XXXXXXX.", "..XXXXX..", ".XXX.XXX.", ".XX...XX."],
    "joystick": [
        "...XXX...", "..XXXXX..", "...XXX...", "....X....", "....X....", "....X....",
        ".XXXXXXX.", "XXXXXXXXX", "XXXXXXXXX"],
    "skull": [
        ".XXXXXX.", "XXXXXXXX", "X..XX..X", "X..XX..X", "XXXXXXXX", ".XX..XX.", ".X.XX.X.", ".XXXXXX."],
    "ghost": [
        "...XXXX...", ".XXXXXXXX.", "XXXXXXXXXX", "XX..XX..XX", "XX..XX..XX",
        "XXXXXXXXXX", "XXXXXXXXXX", "XXXXXXXXXX", "XX.XX.XX.X"],
}


def font(sz):
    return ImageFont.truetype(FONT, sz)


# ---------------------------------------------------------------- audio
def tts(lines, voice, speed):
    from kokoro_onnx import Kokoro
    k = Kokoro(os.path.join(TTS_DIR, "kokoro.onnx"), os.path.join(TTS_DIR, "voices.bin"))
    chunks, timing, t = [], [], 0.05
    lead = np.zeros(int(SR * 0.05), dtype=np.float32)
    chunks.append(lead)
    for line in lines:
        spoken = line.get("say", line["text"])
        a, sr = k.create(spoken, voice=voice, speed=speed, lang="en-us")
        assert sr == SR
        a = a.astype(np.float32)
        # trim silence
        nz = np.where(np.abs(a) > 0.01)[0]
        if len(nz):
            a = a[max(0, nz[0] - 600): nz[-1] + 1200]
        dur = len(a) / SR
        timing.append((t, t + dur, line))
        gap = np.zeros(int(SR * line.get("pause", 0.18)), dtype=np.float32)
        chunks += [a, gap]
        t += dur + len(gap) / SR
    voice_audio = np.concatenate(chunks)
    return voice_audio, timing


def square(freq, n, duty=0.5):
    ph = (np.arange(n) * freq / SR) % 1.0
    return np.where(ph < duty, 1.0, -1.0).astype(np.float32)


def chiptune(total_s, seed):
    rng = random.Random(seed)
    bpm = 132
    step = 60 / bpm / 2
    roots = [rng.choice([0, 3, 5, 7]) for _ in range(4)]
    base = 220.0 * 2 ** (rng.choice([-2, 0, 2, 3]) / 12)
    scale = [0, 3, 5, 7, 10, 12]
    melody = [rng.choice(scale) for _ in range(16)]
    n_total = int(total_s * SR) + SR
    out = np.zeros(n_total, dtype=np.float32)
    nstep = int(step * SR)
    i = 0
    while i * nstep < n_total - nstep:
        bar = (i // 8) % 4
        r = roots[bar]
        env = np.exp(-np.linspace(0, 6, nstep)).astype(np.float32)
        # arpeggio
        arp = [0, 4 if r in (5,) else 3, 7, 12][i % 4]
        f = base * 2 ** ((r + arp) / 12)
        out[i * nstep:(i + 1) * nstep] += 0.18 * square(f, nstep, 0.25) * env
        # bass on even steps
        if i % 2 == 0:
            fb = base / 2 * 2 ** (r / 12)
            out[i * nstep:(i + 1) * nstep] += 0.22 * square(fb, nstep, 0.5) * np.exp(-np.linspace(0, 3, nstep)).astype(np.float32)
        # lead every other bar
        if (i // 16) % 2 == 1 and i % 2 == 0:
            fl = base * 2 * 2 ** (melody[(i // 2) % 16] / 12)
            out[i * nstep:(i + 1) * nstep] += 0.10 * square(fl, nstep, 0.5) * np.exp(-np.linspace(0, 2, nstep)).astype(np.float32)
        # noise hat
        hat = np.random.default_rng(i).uniform(-1, 1, nstep // 4).astype(np.float32) * np.exp(-np.linspace(0, 8, nstep // 4)).astype(np.float32)
        out[i * nstep:i * nstep + len(hat)] += 0.05 * hat
        i += 1
    return out


def blip(n_s=0.25):
    n = int(SR * n_s)
    f = np.linspace(1200, 300, n)
    ph = np.cumsum(f / SR) % 1.0
    return (np.where(ph < 0.5, 1, -1) * np.exp(-np.linspace(0, 5, n)) * 0.3).astype(np.float32)


def coin_sfx():
    n1, n2 = int(SR * 0.07), int(SR * 0.3)
    a = square(988, n1) * 0.25
    b = square(1319, n2) * 0.25 * np.exp(-np.linspace(0, 4, n2)).astype(np.float32)
    return np.concatenate([a, b]).astype(np.float32)


def whoosh(n_s=0.22):
    n = int(SR * n_s)
    noise = np.random.default_rng(7).uniform(-1, 1, n).astype(np.float32)
    env = np.sin(np.linspace(0, np.pi, n)).astype(np.float32) ** 2
    # crude low-pass by moving average
    k = 8
    noise = np.convolve(noise, np.ones(k) / k, mode="same").astype(np.float32)
    return noise * env * 0.25


SPRITES.update({
    "bang": [
        "..XXX..", "..XXX..", "..XXX..", "..XXX..", "..XXX..", "...X...", ".......", "..XXX..", "..XXX.."],
    "trophy": [
        "XXXXXXXXX", "X.XXXXX.X", "X.XXXXX.X", ".XXXXXXX.", "..XXXXX..", "...XXX...", "....X....", "..XXXXX..", ".XXXXXXX."],
    "bomb": [
        ".....X.X", "....X...", "..XXXX..", ".XXXXXX.", "XX.XXXXX", "X.XXXXXX", "XXXXXXXX", ".XXXXXX.", "..XXXX.."],
    "crown": [
        "X...X...X", "XX.XXX.XX", "XXXXXXXXX", "XXXXXXXXX", "X.X.X.X.X", "XXXXXXXXX"],
    "lightning": [
        "....XXX", "...XXX.", "..XXX..", ".XXXXXX", "...XXX.", "..XXX..", ".XX....", "XX....."],
    "tv": [
        "..X...X..", "...X.X...", "XXXXXXXXX", "X.......X", "X.XXXXX.X", "X.XXXXX.X", "X.......X", "XXXXXXXXX", ".X.....X."],
    "money": [
        "XXXXXXXXXXXX", "X..........X", "X.XX....XX.X", "X....XX....X", "X...X..X...X", "X....XX....X", "X.XX....XX.X", "X..........X", "XXXXXXXXXXXX"],
    "clock": [
        "..XXXXX..", ".X.....X.", "X...X...X", "X...X...X", "X...XXX.X", "X.......X", "X.......X", ".X.....X.", "..XXXXX.."],
    "book": [
        "XXXX.XXXX", "X..X.X..X", "X.XX.XX.X", "X..X.X..X", "X.XX.XX.X", "X..X.X..X", "XXXXXXXXX"],
    "car": [
        "...XXXX...", "..X.X..X..", "XXXXXXXXXX", "XXXXXXXXXX", ".XX....XX."],
    "robot": [
        "...X.X...", "..XXXXX..", "..X.X.X..", "..XXXXX..", "XXXXXXXXX", "X.XXXXX.X", "..XX.XX..", "..XX.XX.."],
    "music": [
        "...XXXXX", "...X...X", "...X...X", "...X...X", "XXXX.XXX", "XXXX.XXX"],
})

KEYWORD_ICONS = [
    ("quarter", "coin"), ("coin", "coin"), ("money", "money"), ("rent", "money"), ("budget", "money"),
    ("bought", "money"), ("sued", "book"), ("lawyer", "book"), ("book", "book"), ("wonderland", "book"),
    ("police", "car"), ("racing", "car"), ("truck", "car"), ("bomb", "bomb"), ("fire", "bomb"),
    ("robot", "robot"), ("vcr", "tv"), ("screen", "tv"), ("tv", "tv"), ("weeks", "clock"), ("years", "clock"),
    ("sound", "music"), ("beep", "music"), ("tones", "music"), ("won", "trophy"), ("hit", "trophy"),
    ("best-selling", "trophy"), ("king", "crown"), ("bug", "lightning"), ("glitch", "lightning"),
    ("crash", "bomb"), ("heart", "heart"), ("woman", "heart"),
]

TETRO = [[(0, 0), (1, 0), (2, 0), (3, 0)], [(0, 0), (1, 0), (0, 1), (1, 1)], [(0, 0), (1, 0), (2, 0), (1, 1)],
         [(0, 0), (0, 1), (1, 1), (2, 1)], [(1, 0), (2, 0), (0, 1), (1, 1)]]


# ---------------------------------------------------------------- visuals
def wrap_words(words, fnt, maxw, draw):
    lines, cur = [], []
    for w in words:
        test = " ".join(cur + [w])
        if draw.textlength(test, font=fnt) > maxw and cur:
            lines.append(cur)
            cur = [w]
        else:
            cur.append(w)
    if cur:
        lines.append(cur)
    return lines


def draw_sprite(d, sprite, cx, cy, px, color, shadow):
    rows = SPRITES[sprite]
    h, w = len(rows), len(rows[0])
    x0, y0 = cx - w * px // 2, cy - h * px // 2
    for yy, row in enumerate(rows):
        for xx, c in enumerate(row):
            if c == "X":
                d.rectangle([x0 + xx * px + px // 3, y0 + yy * px + px // 3,
                             x0 + (xx + 1) * px - 1 + px // 3, y0 + (yy + 1) * px - 1 + px // 3], fill=shadow)
    for yy, row in enumerate(rows):
        for xx, c in enumerate(row):
            if c == "X":
                d.rectangle([x0 + xx * px, y0 + yy * px, x0 + (xx + 1) * px - 1, y0 + (yy + 1) * px - 1], fill=color)


def text_c(d, y, txt, fnt, fill, shadow=(0, 0, 0), off=3):
    w = d.textlength(txt, font=fnt)
    x = (W - w) / 2
    d.text((x + off, y + off), txt, font=fnt, fill=shadow)
    d.text((x, y), txt, font=fnt, fill=fill)


# ---------- runner background (original pixel parkour scene) ----------
HERO = [
    "..XXXXXX..",
    ".XXXXXXXX.",
    ".XX.XX.XX.",
    ".XXXXXXXX.",
    ".XXX..XXX.",
    "..XXXXXX..",
]
LEGS_A = ["..X....X..", ".X......X."]
LEGS_B = ["...X..X...", "...X..X..."]


def draw_runner(d, t, top, acc, acc2, bg0, rng_seed):
    """Endless side-scrolling block run in the bottom part of the frame."""
    speed = 150.0
    hx = 140                     # hero screen x
    ground = H - 110             # ground line y
    # sky band
    for y in range(top, H):
        k = (y - top) / (H - top)
        c = tuple(int(bg0[i] * (1 - k) * 0.7 + 8 * k) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    d.rectangle([0, top, W, top + 2], fill=acc2)
    # far hills (slow parallax)
    off = (t * speed * 0.2) % 120
    for i in range(-1, W // 120 + 2):
        x = i * 120 - off
        hgt = 40 + (i * 37 % 5) * 9 + int(((t * speed * 0.2) // 120 + i) * 53 % 4) * 6
        d.rectangle([x, ground - hgt, x + 116, ground], fill=tuple(int(v * 0.35) for v in acc))
    # mid pillars (medium parallax)
    off = (t * speed * 0.5) % 90
    for i in range(-1, W // 90 + 2):
        x = i * 90 - off
        d.rectangle([x + 30, ground - 70, x + 46, ground], fill=tuple(int(v * 0.55) for v in acc2))
    # obstacles in world space
    world = t * speed
    gap = 260
    first = int((world - hx - 80) // gap)
    obstacles = []
    for k in range(first, first + W // gap + 3):
        if k < 2:
            continue
        ox = k * gap
        kind = (k * 7 + rng_seed) % 3
        obstacles.append((ox, kind))
    # ground tiles
    toff = world % 24
    for i in range(-1, W // 24 + 2):
        x = int(i * 24 - toff)
        d.rectangle([x, ground, x + 23, ground + 8], fill=acc)
        d.rectangle([x, ground + 9, x + 23, H], fill=tuple(int(v * 0.4) for v in acc))
        d.rectangle([x + 4, ground + 20, x + 9, ground + 25], fill=tuple(int(v * 0.6) for v in acc))
    # obstacles + coins
    cxw = world + hx
    for ox, kind in obstacles:
        sx = int(ox - world)
        if kind == 0:   # crate stack
            d.rectangle([sx - 22, ground - 42, sx + 22, ground - 1], fill=acc2)
            d.rectangle([sx - 16, ground - 36, sx + 16, ground - 7], outline=(0, 0, 0), width=3)
        elif kind == 1:  # spikes
            for j in range(3):
                bx = sx - 27 + j * 18
                d.polygon([(bx, ground), (bx + 9, ground - 30), (bx + 18, ground)], fill=(240, 240, 240))
        else:            # tall block
            d.rectangle([sx - 18, ground - 60, sx + 18, ground - 1], fill=acc)
            d.rectangle([sx - 18, ground - 60, sx + 18, ground - 52], fill=(255, 255, 255))
        if cxw < ox:     # coin not yet collected
            cy = ground - 130 + int(math.sin(t * 6 + ox) * 4)
            w = 9 if int(t * 8) % 2 else 4
            d.rectangle([sx - w, cy - 10, sx + w, cy + 10], fill=(255, 220, 0))
        elif cxw - ox < 30:  # sparkle after pickup
            r = int((cxw - ox) * 0.8)
            for (dx, dy) in ((r, 0), (-r, 0), (0, r), (0, -r)):
                d.rectangle([sx + dx - 2, ground - 130 + dy - 3, sx + dx + 3, ground - 130 + dy + 3], fill=(255, 240, 120))
    # hero jump arc over nearest obstacle
    lift = 0.0
    for ox, kind in obstacles:
        dx = cxw - ox
        if abs(dx) < 95:
            lift = max(lift, 1 - (dx / 95) ** 2)
    hy = ground - int(lift * 140)
    px = 6
    rows = HERO + (LEGS_A if int(t * 10) % 2 == 0 or lift > 0 else LEGS_B)
    x0, y0 = hx - 5 * px, hy - len(rows) * px
    d.rectangle([hx - 26, ground + 2, hx + 26, ground + 6], fill=(0, 0, 0))  # shadow
    for yy, row in enumerate(rows):
        for xx, c in enumerate(row):
            if c == "X":
                col = (255, 255, 255) if yy in (2,) else acc2
                if yy >= len(HERO):
                    col = (255, 255, 255)
                d.rectangle([x0 + xx * px, y0 + yy * px, x0 + xx * px + px - 1, y0 + yy * px + px - 1], fill=col)
    # eyes
    for ex in (2, 6):
        d.rectangle([x0 + ex * px + 1, y0 + 2 * px, x0 + ex * px + px, y0 + 3 * px - 1], fill=(0, 0, 0))


def render(script, out_path, voice="am_michael", speed=1.14):
    pal = PALETTES[script.get("palette", "purple")]
    bg0, bg1, acc, acc2 = pal
    lines = script["lines"]
    voice_audio, timing = tts(lines, voice, speed)
    total = len(voice_audio) / SR + (1.6 if script.get("series_no") else 0.9)
    n_frames = int(total * FPS)

    # audio mix
    music = chiptune(total, script["id"])[: int(total * SR)]
    mix = np.zeros(int(total * SR) + SR, dtype=np.float32)
    mix[: len(music)] += music * 0.35
    mix[: len(voice_audio)] += voice_audio * 1.0
    b = blip()
    mix[: len(b)] += b
    # coin sfx on the twist line
    for (t0, t1, ln) in timing:
        if ln.get("twist"):
            c = coin_sfx()
            s = int(t0 * SR)
            mix[s:s + len(c)] += c
    mix = mix[: int(total * SR)]
    mix = mix / max(1.0, np.abs(mix).max() / 0.95)
    wav = out_path + ".wav"
    sf.write(wav, mix, SR)

    # word timings
    words = []  # (start, end, word, line_idx)
    for li, (t0, t1, ln) in enumerate(timing):
        ws = ln["text"].split()
        weights = [len(re.sub(r"[^\w]", "", w)) + 2 for w in ws]
        tot = sum(weights)
        t = t0
        for w, wt in zip(ws, weights):
            dt = (t1 - t0) * wt / tot
            words.append((t, t + dt, w, li))
            t += dt

    # extra sfx: whoosh on every line change
    for li, (t0, t1, ln) in enumerate(timing):
        if li > 0 and not ln.get("twist"):
            wsx = whoosh()
            s = max(0, int(t0 * SR) - len(wsx) // 2)
            mix[s:s + len(wsx)] += wsx
    mix = mix / max(1.0, np.abs(mix).max() / 0.95)
    sf.write(wav, mix, SR)

    highlight = set(w.lower() for w in script.get("highlight", []))
    f_tag, f_year, f_game, f_cap, f_hook, f_stamp = font(14), font(64), font(16), font(28), font(26), font(40)
    rng = random.Random(script["id"])
    stars = [(rng.randrange(W), rng.randrange(int(H * 0.6)), rng.random()) for _ in range(110)]

    # per-line visual plan: icon + position + accent swap
    main = script.get("sprite", "controller")
    others = [s for s in SPRITES if s not in (main, "bang")]
    rng.shuffle(others)
    plan = []
    for li, (t0, t1, ln) in enumerate(timing):
        txt = ln["text"].lower()
        icon = ln.get("icon")
        if not icon:
            for kw, sp in KEYWORD_ICONS:
                if kw in txt:
                    icon = sp
                    break
        if not icon:
            icon = "bang" if ln.get("twist") else ([main] + others)[li % (len(others) + 1)]
        side = 0
        plan.append(dict(t0=t0, t1=t1, icon=icon, side=side, twist=bool(ln.get("twist"))))
    twist_times = [p["t0"] for p in plan if p["twist"]]

    # falling pixel blocks
    blocks = [dict(x=rng.randrange(0, W - 24), y0=rng.uniform(-H, 0), v=rng.uniform(25, 70),
                   c=tuple(int(v * 0.45) for v in rng.choice([acc, acc2])), shape=rng.choice(TETRO)) for _ in range(5)]
    particles = []

    ff = subprocess.Popen([
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W*S}x{H*S}", "-r", str(FPS),
        "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out_path], stdin=subprocess.PIPE)

    grad = Image.new("RGB", (W, H))
    gd = ImageDraw.Draw(grad)
    for y in range(H):
        k = y / H
        gd.line([(0, y), (W, y)], fill=tuple(int(bg0[i] * (1 - k) + bg1[i] * k) for i in range(3)))

    year_s = script["year"]
    prev_li = -1
    for fi in range(n_frames):
        t = fi / FPS
        # current line
        li = max([i for i, p in enumerate(plan) if p["t0"] <= t] or [0])
        p = plan[li]
        lt = t - p["t0"]  # time since line start
        a1, a2 = (acc, acc2) if li % 2 == 0 else (acc2, acc)
        since_twist = min([t - tt for tt in twist_times if t >= tt] or [99])

        im = grad.copy()
        d = ImageDraw.Draw(im)
        # stars
        for (sx, sy, ph) in stars:
            if math.sin(t * 3 + ph * 10) > -0.3:
                d.rectangle([sx, sy, sx + 1, sy + 1], fill=(255, 255, 255) if ph > 0.5 else a2)
        # falling tetrominos (background)
        for b in blocks:
            y = (b["y0"] + b["v"] * t) % (H * 0.65 + 60) - 60
            for (bx, by) in b["shape"]:
                x0, y0 = b["x"] + bx * 8, int(y) + by * 8
                d.rectangle([x0, y0, x0 + 6, y0 + 6], outline=b["c"])
        # synthwave floor, speeds up after twist
        horizon = int(H * 0.66)
        if script.get("bg") == "runner":
            draw_runner(d, t, horizon, acc, acc2, bg0, script["id"])
        else:
            speed = 2
            for k in range(1, 14):
                z = (k + (t * speed) % 1)
                y = horizon + int((H - horizon) * (1 / (14 - z + 1)) * 1.6)
                if y < H:
                    d.line([(0, y), (W, y)], fill=a1, width=1)
            for k in range(-12, 13):
                d.line([(W / 2 + k * 8, horizon), (W / 2 + k * 70, H)], fill=a1, width=1)
            d.rectangle([0, horizon - 2, W, horizon], fill=a2)

        if script.get("series_no"):
            text_c(d, 24, f"PIXEL LORE  *  GAMING SECRET #{script['series_no']}", f_tag, a2, off=2)
        else:
            text_c(d, 24, "PIXEL LORE", f_tag, a2, off=2)

        # year: rolling digits then pop; shrinks after hook
        shown = year_s
        if t < 2.6:
            text_c(d, 60, shown, f_year, a1, off=5)
            text_c(d, 140, script["game"].upper(), f_game, (255, 255, 255), off=2)
        else:
            k = min(1.0, (t - 2.6) / 0.3)
            fy = font(int(64 - 34 * k))
            text_c(d, int(60 - 10 * k), shown, fy, a1, off=4)
            text_c(d, int(140 - 46 * k), script["game"].upper(), f_game, (255, 255, 255), off=2)

        # icon: pop-in with overshoot, slides from side, bobs
        e = min(1.0, lt / 0.28)
        scale = (1 - (1 - e) ** 3) * (1 + 0.25 * math.sin(e * math.pi)) if e < 1 else 1.0
        px = max(1, int(10 * scale)) if not p["twist"] else max(1, int(13 * scale))
        cx = W // 2 + int(p["side"] * 120 * (1 - min(1, lt / 0.4)) * 0) + p["side"] * 90
        cy = 300 + int(math.sin(t * 4) * 7)
        if scale > 0.05:
            draw_sprite(d, p["icon"], cx, cy, px, a2 if not p["twist"] else (255, 230, 0), (0, 0, 0))
        # small companion icon on the opposite side (more on screen)
        if False:
            comp = plan[(li + 1) % len(plan)]["icon"] if plan[(li + 1) % len(plan)]["icon"] != "bang" else main
            draw_sprite(d, comp, W // 2 - p["side"] * 150, 260 + int(math.cos(t * 5) * 9), 5, a1, (0, 0, 0))

        # captions
        line_words = [w for w in words if w[3] == li]
        shown_w = [w for w in line_words if w[0] <= t]
        if shown_w:
            fc, rh = f_cap, 46
            wrapped = wrap_words([w[2] for w in line_words], fc, W - 50, d)
            if len(wrapped) > 3:  # long line: smaller text so the box stays above the runner
                fc, rh = font(22), 36
                wrapped = wrap_words([w[2] for w in line_words], fc, W - 50, d)
            box_h = len(wrapped) * rh + 24
            y = 470
            # box slides up on line start
            yo = int((1 - min(1.0, lt / 0.15)) * 30)
            d.rectangle([14, y - 16 + yo, W - 14, y - 16 + box_h + yo], fill=(0, 0, 0))
            d.rectangle([14, y - 16 + yo, W - 14, y - 16 + box_h + yo], outline=a1, width=3)
            idx = 0
            for row in wrapped:
                roww = d.textlength(" ".join(row), font=fc)
                x = (W - roww) / 2
                for w in row:
                    if idx < len(shown_w):
                        key = re.sub(r"[^\w]", "", w).lower()
                        col = (255, 230, 0) if (key in highlight or p["twist"]) else (255, 255, 255)
                        cur = shown_w[-1] is line_words[idx]
                        dy = -4 if cur else 0
                        if cur and col == (255, 255, 255):
                            col = a2
                        d.text((x + 2, y + 2 + yo + dy), w, font=fc, fill=(60, 60, 60))
                        d.text((x, y + yo + dy), w, font=fc, fill=col)
                    x += d.textlength(w + " ", font=fc)
                    idx += 1
                y += rh

        # hook banner
        if t < 2.4 and script.get("hook"):
            flash = int(t * 8) % 2 == 0
            d.rectangle([0, 388, W, 446], fill=a1 if flash else a2)
            text_c(d, 404, script["hook"], f_hook, (0, 0, 0), shadow=(255, 255, 255), off=1)

        # twist effects: stamp + particles
        if 0 <= since_twist < 1.2:
            if since_twist < 1 / FPS * 1.5:
                for _ in range(28):
                    ang = rng.uniform(0, 2 * math.pi)
                    sp = rng.uniform(80, 420)
                    particles.append([W / 2, 300, math.cos(ang) * sp, math.sin(ang) * sp - 120, t,
                                      rng.choice([acc, acc2, (255, 255, 255), (255, 230, 0)])])
            st = min(1.0, since_twist / 0.15)
            fs = font(int(40 + 30 * (1 - st)))
            txt = "WHAT?!"
            ang_off = int(math.sin(since_twist * 30) * 3)
            ww = d.textlength(txt, font=fs)
            d.text(((W - ww) / 2 + 4, 390 + 4 + ang_off), txt, font=fs, fill=(0, 0, 0))
            d.text(((W - ww) / 2, 390 + ang_off), txt, font=fs, fill=(255, 230, 0))
        alive = []
        for pt in particles:
            age = t - pt[4]
            if age < 1.0:
                x = pt[0] + pt[2] * age
                y = pt[1] + pt[3] * age + 300 * age * age
                sz = 6 if age < 0.5 else 4
                d.rectangle([x, y, x + sz, y + sz], fill=pt[5])
                alive.append(pt)
        particles = alive

        # end card: follow for next secret
        if script.get("series_no") and t > total - 1.5:
            d.rectangle([0, 388, W, 446], fill=a2)
            text_c(d, 404, ("FOLLOW FOR MORE" if script['series_no'] >= 28 else f"FOLLOW FOR #{script['series_no'] + 1}"), f_hook, (0, 0, 0), shadow=(255, 255, 255), off=1)
        # progress bar
        d.rectangle([0, H - 10, int(W * t / total), H], fill=a2)

        # camera: zoom punch + shake on twist, slow drift otherwise
        zoom = 1.0
        shx = shy = 0
        if 0 <= since_twist < 0.45:
            zoom += 0.05 * (1 - since_twist / 0.45)
            shx, shy = rng.randint(-4, 4), rng.randint(-4, 4)
        pass
        if zoom != 1.0 or shx or shy:
            cw, ch = int(W / zoom), int(H / zoom)
            x0 = max(0, min(W - cw, (W - cw) // 2 + shx))
            y0 = max(0, min(H - ch, (H - ch) // 2 + shy))
            im = im.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.NEAREST)

        arr = np.asarray(im).copy()
        # glitch transition at each line start
        if li > 0 and lt < 0.05:
            for _ in range(2):
                y0 = rng.randrange(0, H - 30)
                hh = rng.randrange(6, 30)
                arr[y0:y0 + hh] = np.roll(arr[y0:y0 + hh], rng.randint(-14, 14), axis=1)
        # white flash on twist
        if 0 <= since_twist < 0.08:
            arr = (arr * 0.3 + 255 * 0.7).astype(np.uint8)
        big = np.repeat(np.repeat(arr, S, axis=0), S, axis=1)
        big[::4] = (big[::4] * 0.82).astype(np.uint8)
        ff.stdin.write(big.tobytes())
    ff.stdin.close()
    ff.wait()
    os.remove(wav)
    return total


if __name__ == "__main__":
    script = json.load(open(sys.argv[1]))
    out = sys.argv[2]
    dur = render(script, out, voice=script.get("voice", "am_michael"))
    print(f"{out}: {dur:.1f}s")
