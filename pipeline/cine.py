import math, random, subprocess, re, sys
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageChops
from make_video import tts, font, SR, FPS
W, H = 540, 960
BAR = 74
def sky(top, bot):
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    for y in range(H):
        k = y / H; d.line([(0, y), (W, y)], fill=tuple(int(a*(1-k)+b*k) for a, b in zip(top, bot)))
    return im
R = random.Random(3)
STARS = [(R.randrange(W), R.randrange(500), R.random()) for _ in range(150)]
def stars(d, t):
    for x, y, p in STARS:
        if math.sin(t*2 + p*30) > -0.4: d.rectangle([x, y, x+1, y+1], fill=(230,230,255))
def person(d, x, y, t, s=8, top=(200,50,50), walk=False, shade=None):
    def r(a, b, c, e, col): d.rectangle([x+a*s, y+b*s, x+c*s-1, y+e*s-1], fill=shade or col)
    ph = int(t*6) % 2 if walk else 0
    r(-2,-16,2,-12,(232,190,150)); r(-3,-17,2,-14,top); r(0,-14,1,-13,(30,30,50)); r(-2,-12,2,-6,top)
    if ph: r(-3,-6,-1,0,(60,60,66)); r(1,-6,3,-1,(95,95,105))
    else: r(-2,-6,0,0,(60,60,66)); r(0,-6,2,0,(95,95,105))
HUD = []
def big(d, y, s, size, fill, stroke=6):
    HUD.append((y, s, size, fill, stroke))
def paint(d, y, s, size, fill, stroke):
    while d.textlength(s, font=font(size)) > W - 40: size -= 2
    f = font(size); d.text(((W - d.textlength(s, font=f))/2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0,0,0))
FOG = []
def backdrop(im, i, t):
    fog = FOG[i]
    for depth, (base, amp, dark, spd) in enumerate(((600, 150, .55, 6), (680, 110, .34, 16), (750, 70, .2, 34))):
        r = random.Random(20 + depth); pts = [r.random() for _ in range(64)]
        off = t*spd + depth*130
        d = ImageDraw.Draw(im)
        poly = [(0, H)]
        for x in range(0, W+24, 12):
            u = (x + off)/90; a = int(u); f = u - a
            v = pts[a % 64]*(1-f) + pts[(a+1) % 64]*f
            y = int((base - v*amp)//12*12)
            poly += [(x, y), (x+12, y)]
        poly.append((W+24, H))
        d.polygon(poly, fill=tuple(int(c*dark) for c in fog))
        veil = Image.new("RGB", (W, H), fog)
        m = Image.new("L", (W, H), 0); md = ImageDraw.Draw(m)
        for y in range(base-40, base+80, 4):
            md.rectangle([0, y, W, y+3], fill=int(60*max(0, 1-abs(y-base-20)/60)))
        im.paste(veil, (0, 0), m)
    cl = Image.new("L", (W, H), 0); cd_ = ImageDraw.Draw(cl); r = random.Random(5)
    for _ in range(7):
        x = (r.randrange(W+300) - t*r.uniform(6, 20)) % (W+300) - 150; y = r.randrange(120, 430)
        for j in range(4):
            cd_.rectangle([x+j*26, y - (14 if j in (1, 2) else 0), x+j*26+40, y+16], fill=50)
    im.paste(Image.new("RGB", (W, H), tuple(min(255, c+80) for c in fog)), (0, 0), cl.filter(ImageFilter.GaussianBlur(7)))
def camera(im, cx, cy, z, sx, sy):
    cw, ch = W/z, H/z
    x = max(0, min(W-cw, cx - cw/2 + sx)); y = max(0, min(H-ch, cy - ch/2 + sy))
    big_ = im.resize((W*2, H*2), Image.NEAREST)
    return big_.resize((W, H), Image.BILINEAR, box=(x*2, y*2, (x+cw)*2, (y+ch)*2))
def bloom(im):
    small = im.resize((W//4, H//4), Image.BILINEAR)
    hi = small.point(lambda v: max(0, v-150)*2).filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BILINEAR)
    return ImageChops.screen(im, hi)
PR = random.Random(11)
DUST = [(PR.randrange(W), PR.randrange(H), PR.uniform(.3, 1), PR.random()) for _ in range(70)]
def particles(im, t, i):
    layer = Image.new("RGB", (W, H)); d = ImageDraw.Draw(layer)
    warm = i in (0, 6); ember = i in (2, 3, 4, 7)
    for x, y, sp, ph in DUST:
        px = (x + t*40*sp + math.sin(t*1.5 + ph*9)*14) % W
        py = (y - t*(120 if ember else 22)*sp) % H
        r = 1 + int(sp*2.2)
        col = (255,120,40) if ember else (255,210,140) if warm else (170,190,255)
        tw = .55 + .45*math.sin(t*4 + ph*20)
        d.ellipse([px-r, py-r, px+r, py+r], fill=tuple(int(c*tw) for c in col))
    glow = layer.filter(ImageFilter.GaussianBlur(3))
    return ImageChops.screen(ImageChops.screen(im, glow), layer)

def render(ep, out):
    FOG[:] = ep["fog"]
    lines = [dict(text=x[1:] if x.startswith("*") else x, twist=x.startswith("*"), pause=0.3) for x in ep["lines"]]
    voice, timing = tts(lines, "am_onyx", 1.08)
    T = len(voice)/SR + 1.6
    N = int(T*FPS)
    starts = [a for a, b, l in timing]; starts[0] = 0
    twists = [i for i, l in enumerate(lines) if l["twist"]]
    words = []
    for li, (t0, t1, l) in enumerate(timing):
        ws = l["text"].split(); wt = [len(re.sub(r"\W", "", w)) + 2 for w in ws]; t = t0
        for w, k in zip(ws, wt):
            dd = (t1 - t0)*k/sum(wt); words.append((t, t+dd, w, li)); t += dd
    rng = np.random.default_rng(ep["no"])
    n = int(T*SR); tt = np.arange(n)/SR; ramp = np.clip(tt/T, 0, 1)
    mix = ((np.sin(2*np.pi*55*tt) + 0.6*np.sin(2*np.pi*82.4*tt + np.sin(tt*2)))*(0.04 + 0.07*ramp)).astype(np.float32)
    def add(t, sig):
        s0 = max(0, int(t*SR)); e = min(n, s0+len(sig))
        if s0 < n: mix[s0:e] += sig[:e-s0]
    def boom(v):
        x = np.arange(int(SR*0.9))/SR; f = 90*np.exp(-x*3) + 32
        return (np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-x*4)*v + rng.standard_normal(len(x))*np.exp(-x*25)*v*0.3).astype(np.float32)
    def braam(v):
        x = np.arange(int(SR*2.2))/SR
        y = sum(((x*f) % 1 - 0.5) for f in (55, 55.4, 110.3, 164.8))
        y = np.convolve(y, np.ones(24)/24, "same")
        return (np.tanh(y*2)*np.minimum(1, x/0.05)*np.exp(-x*1.6)*v).astype(np.float32)
    def riser(dur):
        x = np.arange(int(SR*dur))/SR; k = x/dur
        return ((np.sin(2*np.pi*np.cumsum(150+900*k**2)/SR)*0.6 + rng.standard_normal(len(x))*0.4)*k**3*0.2).astype(np.float32)
    def pad(freqs, dur, v):
        x = np.arange(int(SR*dur))/SR
        y = sum(np.sin(2*np.pi*f*x) + 0.6*np.sin(2*np.pi*f*1.004*x) + 0.25*np.sin(2*np.pi*f*2.002*x) for f in freqs)
        env = np.minimum(1, x/0.8)*np.minimum(1, (dur-x)/0.8)
        return (y*env*v/len(freqs)).astype(np.float32)
    chords = [(110,130.8,164.8),(87.3,110,130.8),(73.4,87.3,110),(82.4,103.8,123.5)]
    for k in range(6): add(k*T/6, pad(chords[k % 4], T/6+0.8, 0.07+0.012*k))
    add(0, braam(0.24))
    for i, s0 in enumerate(starts): add(s0, boom(0.5 if lines[i]["twist"] else 0.24))
    for i in twists: add(starts[i]-1.2, riser(1.2)); add(starts[i], braam(0.34))
    if twists:
        t = starts[twists[0]]
        while t < T: add(t, boom(0.16)); add(t+0.18, boom(0.11)); t += 0.9
    mix *= 0.9
    wet = voice.copy()
    for dl, g in ((0.043,.2), (0.089,.14), (0.151,.09), (0.233,.06)):
        k = int(SR*dl); wet[k:] += voice[:-k]*g
    mix[:len(wet)] += wet
    mix /= max(1.0, np.abs(mix).max()/0.97)
    sf.write(out + ".wav", mix, SR)
    ff = subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W*2}x{H*2}","-r",str(FPS),"-i","-",
        "-i",out+".wav","-c:v","libx264","-preset","medium","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-shortest",
        "-movflags","+faststart",out], stdin=subprocess.PIPE)
    vig = Image.new("L", (W, H), 0); vd = ImageDraw.Draw(vig)
    for j in range(70): vd.rectangle([j*2, j*3, W-j*2, H-j*3], fill=int(255*min(1, j/45)))
    black = Image.new("RGB", (W, H))
    PR = random.Random(11)
    dust = [(PR.randrange(W), PR.randrange(H), PR.uniform(.3, 1), PR.random()) for _ in range(60)]
    rnd = random.Random(ep["no"])
    for fi in range(N):
        t = fi/FPS
        i = max(k for k, s0 in enumerate(starts) if s0 <= t)
        lt = t - starts[i]; dur = (starts[i+1] if i+1 < len(starts) else T) - starts[i]
        HUD.clear()
        scene = ep["scenes"][i]
        im = scene["draw"](t, lt, dur)
        shots = scene["shots"]
        shot = [sh for sh in shots if sh[0]*dur <= lt][-1]; idx = shots.index(shot)
        end = shots[idx+1][0] if idx+1 < len(shots) else 1
        u = max(0, min(1, (lt/dur - shot[0])/(end - shot[0]))); u = u*u*(3-2*u)
        z = shot[3] + (shot[4]-shot[3])*u + 0.10*math.exp(-lt*9)
        amp = 11*math.exp(-lt*2.5) if lines[i]["twist"] else 0
        im = camera(im, shot[1], shot[2], z, rnd.uniform(-amp, amp), rnd.uniform(-amp, amp))
        layer = Image.new("RGB", (W, H)); ld = ImageDraw.Draw(layer)
        for x, y, sp, ph in dust:
            px = (x + t*40*sp + math.sin(t*1.5+ph*9)*14) % W; py = (y - t*30*sp) % H; r = 1 + int(sp*2.2)
            tw = .55 + .45*math.sin(t*4 + ph*20)
            ld.ellipse([px-r, py-r, px+r, py+r], fill=tuple(int(c*tw) for c in ep["dust"]))
        im = ImageChops.screen(ImageChops.screen(im, layer.filter(ImageFilter.GaussianBlur(3))), layer)
        im = bloom(im)
        im = ImageEnhance.Contrast(im).enhance(1.08)
        im = Image.composite(im, black, vig)
        fade = min(1, (T-t)/0.35)
        if lines[i]["twist"] is False and i > 0: fade *= min(1, 0.35 + lt/0.2)
        if fade < 1: im = Image.blend(black, im, max(0, fade))
        d = ImageDraw.Draw(im)
        for h in HUD: paint(d, *h)
        lw = [w for w in words if w[3] == i]
        chunks, cur = [], []
        for w in lw:
            if cur and (len(cur) == 3 or sum(len(x[2]) for x in cur) + len(w[2]) > 13 or cur[-1][2][-1] in ".?,"):
                chunks.append(cur); cur = []
            cur.append(w)
        if cur: chunks.append(cur)
        ch = [c for c in chunks if c[0][0] <= t]
        if ch:
            c = ch[-1]; vis = [x for x in c if x[0] <= t]; size = 40
            line = " ".join(q[2].upper() for q in c)
            while d.textlength(line, font=font(size)) > W - 50: size -= 2
            f = font(size); x = (W - d.textlength(line, font=f))/2
            for q in c:
                s_ = q[2].upper()
                if q in vis:
                    act = q is vis[-1]
                    d.text((x, 700 - (8 if act else 0)), s_, font=f, fill=(255,230,0) if act else (255,255,255), stroke_width=7, stroke_fill=(0,0,0))
                x += d.textlength(s_ + " ", font=f)
        if lt < 0.07 and lines[i]["twist"]: im = Image.blend(im, Image.new("RGB", (W, H), (255,255,255)), 0.6)
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, W, BAR], fill=(0,0,0)); d.rectangle([0, H-BAR, W, H], fill=(0,0,0))
        d.rectangle([0, BAR-3, int(W*t/T), BAR], fill=(255,230,0))
        paint(d, 34, f"PIXEL LORE * GAMING SECRET #{ep['no']}", 14, (190,190,200), 0)
        if t > T - 1.5:
            d.rectangle([0, 780, W, 832], fill=(255,230,0))
            paint(d, 794, f"FOLLOW FOR #{ep['no']+1}", 24, (0,0,0), 0)
        ff.stdin.write(im.resize((W*2, H*2), Image.NEAREST).tobytes())
    ff.stdin.close(); ff.wait()
    print(out, round(T, 1))
