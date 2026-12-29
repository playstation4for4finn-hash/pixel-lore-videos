# hand-built cinematic scenes, all original pixel art
import math, random, sys
from PIL import Image, ImageDraw
from cine import *

def base(top, bot, i=None, t=0, hills=False):
    im = sky(top, bot)
    if hills: backdrop(im, i, t)
    return im, ImageDraw.Draw(im)

def floor(d, y, a, b, step=54):
    d.rectangle([0, y, W, H], fill=a)
    for k in range(0, H-y, 27):
        for x in range(-step, W+step, step):
            d.rectangle([x + (k//27 % 2)*step//2, y+k, x + (k//27 % 2)*step//2 + step-3, y+k+24], outline=b)

def cone(im, x, y, wb, col=(60,50,30), top=0):
    layer = Image.new("RGB", (W, H)); ld = ImageDraw.Draw(layer)
    ld.polygon([(x-14, top), (x+14, top), (x+wb, y), (x-wb, y)], fill=col)
    ld.ellipse([x-wb, y-22, x+wb, y+22], fill=col)
    return ImageChops.screen(im, layer.filter(ImageFilter.GaussianBlur(8)))

def wave(d, y, t, col, amp=90, cut=1.0, x0=40, x1=500):
    for x in range(x0, int(x0 + (x1-x0)*cut), 10):
        h = int(amp*abs(math.sin(x*0.051 + t*7)*math.sin(x*0.013 + t*2))) + 4
        d.rectangle([x, y-h, x+6, y+h], fill=col)

W1 = [(0,270,480,1.0,1.12)]
def shot(*s): return list(s)

# ---------------- 13: the oof ----------------
def bubble(d, x, y, s, size, t):
    w = int(d.textlength(s, font=font(size))) + 40
    d.rectangle([x-w//2, y-20, x+w//2, y+size+20], fill=(255,255,255), outline=(0,0,0), width=6)
    d.polygon([(x-16, y+size+20), (x+16, y+size+20), (x, y+size+52)], fill=(255,255,255))
    d.text((x-(w-40)//2, y), s, font=font(size), fill=(200,30,40))

def o1(t, lt, dur):
    im, d = base((10,8,30), (60,20,60)); stars(d, t)
    im = cone(im, 270, 760, 170, (90,70,40)); d = ImageDraw.Draw(im)
    floor(d, 760, (30,24,40), (60,48,76)); person(d, 270, 760, t, 12)
    bubble(d, 270, 330 + int(math.sin(t*5)*6), "OOF!", 54, t)
    return im
def o2(t, lt, dur):
    im, d = base((40,4,10), (10,0,0))
    n = int(1 + min(1, lt/(dur*0.9))*998)
    big(d, 180, "DEATHS", 30, (255,255,255)); big(d, 230, f"{n}", 66, (255,70,70))
    floor(d, 760, (30,20,24), (60,40,46))
    ph = (lt*1.8) % 1
    r = random.Random(int(lt*1.8))
    if ph < .45: person(d, 270, 760, t, 12)
    else:
        for _ in range(60):
            k = (ph-.45)/.55
            x = 270 + r.uniform(-260, 260)*k; y = 670 + r.uniform(-260, 80)*k + 380*k*k
            d.rectangle([x, y, x+14, y+14], fill=r.choice([(200,50,50),(232,190,150),(95,95,105)]))
        big(d, 420, "OOF!", 40, (255,230,0))
    return im
def o3(t, lt, dur):
    im, d = base((2,2,10), (20,10,40)); stars(d, t)
    wave(d, 480, t, (0,255,230), 110)
    big(d, 220, "A DIFFERENT", 32, (255,255,255)); big(d, 270, "GAME", 54, (255,230,0))
    big(d, 610, "?", 70, (255,255,255))
    return im
def o4(t, lt, dur):
    im, d = base((30,16,4), (90,50,20))
    im = cone(im, 270, 700, 200, (90,66,30)); d = ImageDraw.Draw(im)
    floor(d, 700, (50,30,16), (90,56,28))
    k = min(1, lt/0.6); y = 300 + int((1-k)**3*-300)
    d.rectangle([150, y, 390, y+320], fill=(60,20,24), outline=(230,190,90), width=8)
    d.ellipse([200, y+40, 340, y+180], fill=(230,190,90)); d.ellipse([240, y+80, 300, y+140], fill=(60,20,24))
    d.text((270 - d.textlength("MESSIAH", font=font(26))/2, y+220), "MESSIAH", font=font(26), fill=(255,255,255))
    d.text((270 - d.textlength("2000", font=font(30))/2, y+262), "2000", font=font(30), fill=(255,230,0))
    return im
def o5(t, lt, dur):
    im, d = base((8,8,12), (30,30,40))
    k = min(1, lt/(dur*0.55))
    big(d, 190, "2022", 72, (255,230,0))
    wave(d, 470, t, (255,70,70), 100, 1 - k)
    if k >= 1:
        d.line([(60,470),(480,470)], fill=(120,120,130), width=8)
        big(d, 520, "REPLACED", 44, (255,70,70))
    return im
def o6(t, lt, dur):
    im, d = base((40,60,120), (250,150,90), 0, t, True)
    floor(d, 760, (60,40,40), (100,70,60))
    for k, c in enumerate([(200,50,50),(40,140,200),(80,170,70),(230,180,40),(150,70,200)]):
        person(d, 90+k*90, 760, t+k*.3, 8, c)
    big(d, 220, "BRING IT", 40, (255,255,255)); big(d, 280, "BACK?", 62, (255,230,0))
    return im

# ---------------- 14: almost dead ----------------
def lobby(d, t, players, total=10):
    for k in range(total):
        x = 75 + (k % 5)*98; y = 560 + (k//5)*170
        d.ellipse([x-36, y-14, x+36, y+14], fill=(30,34,52))
        if k < players: person(d, x, y, t+k*.2, 7, [(200,50,50),(40,140,200),(80,170,70),(230,180,40),(150,70,200)][k % 5])
def a1(t, lt, dur):
    im, d = base((6,6,16), (20,16,34))
    lobby(d, t, 1)
    big(d, 190, "PLAYERS", 30, (200,200,220)); big(d, 240, "1/10", 72, (255,70,70))
    return im
def a2(t, lt, dur):
    im, d = base((4,8,20), (16,24,40)); stars(d, t)
    big(d, 200, "2018", 84, (255,230,0))
    d.rectangle([90, 420, 450, 660], fill=(12,14,24), outline=(120,130,160), width=8)
    d.rectangle([240, 660, 300, 720], fill=(120,130,160)); d.rectangle([180, 720, 360, 736], fill=(120,130,160))
    big(d, 500, "0 VIEWERS", 26, (130,140,170))
    r = random.Random(int(t*3))
    for _ in range(8):
        y = r.randrange(430, 650); d.rectangle([96, y, 444, y+2], fill=(50,56,80))
    return im
def a3(t, lt, dur):
    im, d = base((10,4,30), (80,20,110))
    big(d, 180, "2020", 84, (255,230,0))
    for k in range(9):
        show = lt > 0.15 + k*(dur*0.6/9)
        x = 40 + (k % 3)*160; y = 330 + (k//3)*130
        d.rectangle([x, y, x+140, y+105], fill=(20,20,34), outline=(0,255,230) if show else (60,60,80), width=5)
        if show:
            person(d, x+52, y+100, t+k, 5, [(200,50,50),(40,140,200),(80,170,70)][k % 3])
            d.ellipse([x+112, y+10, x+128, y+26], fill=(255,40,60))
    return im
def a4(t, lt, dur):
    im, d = base((30,60,130), (250,140,100))
    k = min(1, lt/(dur*0.8)); e = k*k
    d.rectangle([0, 780, W, H], fill=(20,20,40))
    r = random.Random(4)
    for _ in range(int(10 + 520*e)):
        x = r.randrange(0, W); y = r.randrange(400, 800)
        person(d, x, y, t+x, 3 if y < 620 else 4, r.choice([(200,50,50),(40,140,200),(80,170,70),(230,180,40),(150,70,200)]))
    big(d, 190, "EVERYONE", 48, (255,255,255)); big(d, 260, "PLAYS IT", 48, (255,230,0))
    return im
def a5(t, lt, dur):
    im, d = base((20,2,6), (60,8,14))
    big(d, 190, "WHO IS SUS?", 38, (255,70,70))
    floor(d, 760, (20,8,10), (50,20,26))
    pick = int(t*3) % 4
    im = cone(im, 90+pick*120, 760, 66, (110,30,30), 250); d = ImageDraw.Draw(im)
    for k, c in enumerate([(200,50,50),(40,140,200),(80,170,70),(230,180,40)]):
        person(d, 90+k*120, 760, t, 9, c)
    return im

# ---------------- 15: the stage play ----------------
TEAL = (30,170,170)
def stage(d, t, openk=1.0, lit=True):
    d.rectangle([0, 760, W, H], fill=(96,60,32))
    for x in range(0, W, 60): d.line([(x, 760), (270 + (x-270)*2, H)], fill=(60,36,18), width=4)
    d.rectangle([0, 752, W, 764], fill=(210,160,70))
def curtains(d, openk):
    wdt = int(270*(1-openk)) + 46
    for side in (0, 1):
        for k in range(0, wdt, 30):
            x = k if side == 0 else W - k - 30
            d.rectangle([x, 74, x+29, 790 + (k//30 % 2)*14], fill=(170,24,36) if k//30 % 2 else (130,12,26))
    d.rectangle([0, 74, W, 130], fill=(150,18,30))
    for x in range(0, W, 45): d.ellipse([x, 108, x+45, 150], fill=(150,18,30))
def block(d, x, y, n=3, bolts=True):
    d.rectangle([x, y, x+n*54, y+54], fill=(210,140,50), outline=(90,50,10), width=5)
    if bolts:
        for bx in (x+8, x+n*54-20):
            for by in (y+8, y+34): d.ellipse([bx, by, bx+12, by+12], fill=(235,235,240), outline=(60,60,70), width=2)
def s1(t, lt, dur):
    im, d = base((30,40,110), (100,160,240))
    stage(d, t); block(d, 90, 500); block(d, 330, 390, 2)
    person(d, 150 + int(lt*50), 760, t, 9, TEAL, True)
    curtains(d, max(0, min(1, (lt-0.1)/(dur*0.6))))
    big(d, 200, "A STAGE", 46, (255,255,255)); big(d, 265, "PLAY?", 62, (255,230,0))
    return im
def s2(t, lt, dur):
    im, d = base((30,40,110), (100,160,240))
    stage(d, t); curtains(d, min(1, lt/(dur*0.9))); person(d, 270, 760, t, 9, TEAL)
    im = cone(im, 270, 760, 130, (100,90,50))
    return im
def s3(t, lt, dur):
    im, d = base((24,30,80), (80,120,200))
    stage(d, t)
    for x, y, n in ((70,480,3), (320,330,2)):
        sw = int(math.sin(t*2 + x)*8)
        for rx in (x+18, x+n*54-18): d.line([(rx, 74), (rx+sw, y)], fill=(230,220,190), width=5)
        block(d, x+sw, y, n)
    person(d, 150 + int(math.sin(t*2+70)*8), 480, t, 7, TEAL)
    curtains(d, 1)
    return im
def s4(t, lt, dur):
    im, d = base((20,30,70), (60,90,160))
    stage(d, t)
    d.rectangle([330, 470, 470, 760], fill=(2,2,6), outline=(210,160,70), width=8)
    k = min(1, lt/(dur*0.85))
    person(d, int(100 + 300*k), 760, t, 9, TEAL, True, None if k < .8 else (26,26,40))
    curtains(d, 1)
    return im
def s5(t, lt, dur):
    im, d = base((0,0,4), (10,8,16))
    for k in range(5):
        x = 60 + k*105; d.rectangle([x, 74, x+10, 800], fill=(40,32,24))
    for y in (250, 420, 590): d.line([(0, y), (W, y+40)], fill=(46,38,28), width=8)
    floor(d, 780, (18,14,12), (34,28,22))
    im = cone(im, 270, 790, 110, (60,60,80)); d = ImageDraw.Draw(im)
    person(d, 270, 780, t, 9, TEAL, False)
    big(d, 250, "BACKSTAGE", 46, (255,255,255))
    return im
def s6(t, lt, dur):
    im, d = base((50,10,20), (20,4,10))
    stage(d, t)
    for k in range(3):
        im = cone(im, 140 + k*130 + int(math.sin(t*2+k*2)*60), 760, 70, (90,70,30), 120)
    d = ImageDraw.Draw(im)
    person(d, 270, 760, t, 11, TEAL)
    r = random.Random(9)
    for _ in range(90):
        x = r.randrange(W); y = (r.randrange(H) + t*r.uniform(60,160)) % 750
        d.rectangle([x, y, x+7, y+11], fill=r.choice([(255,230,0),(0,255,230),(255,70,130),(120,220,90)]))
    curtains(d, 1)
    big(d, 220, "IT WAS ALL", 40, (255,255,255)); big(d, 280, "A SHOW", 58, (255,230,0))
    return im

# ---------------- 16: the fan map ----------------
SAND, DARK = (206,164,100), (132,96,52)
def crate(d, x, y, s=80):
    d.rectangle([x, y-s, x+s, y], fill=(150,100,50), outline=(80,50,20), width=6)
    d.line([(x+6, y-s+6), (x+s-6, y-6)], fill=(80,50,20), width=7)
def arena(t):
    im, d = base((70,130,200), (250,205,140))
    d.ellipse([380, 180, 470, 270], fill=(255,240,180))
    for x, y in ((0,430), (90,380), (370,410), (450,350)):
        d.rectangle([x, y, x+110, 760], fill=DARK)
        for wy in range(y+30, 720, 90): d.rectangle([x+34, wy, x+70, wy+44], fill=(66,46,28))
    d.rectangle([150, 470, 390, 760], fill=SAND)
    d.ellipse([205, 510, 335, 640], fill=(66,46,28)); d.rectangle([205, 575, 335, 760], fill=(66,46,28))
    for y in range(470, 760, 30): d.line([(150, y), (205, y)], fill=DARK, width=3); d.line([(335, y), (390, y)], fill=DARK, width=3)
    d.rectangle([0, 760, W, H], fill=(182,140,82))
    r = random.Random(2)
    for _ in range(160):
        x = r.randrange(W); y = r.randrange(764, 890); d.rectangle([x, y, x+9, y+5], fill=DARK)
    return im, d
def d1(t, lt, dur):
    im, d = arena(t)
    crate(d, 40, 760, 90); crate(d, 60, 670); crate(d, 410, 760, 100)
    person(d, 270, 760, t, 8, (60,70,60))
    big(d, 200, "MADE BY", 40, (255,255,255)); big(d, 255, "A FAN", 66, (255,230,0))
    return im
def monitor(d, x, y, w, h):
    d.rectangle([x, y, x+w, y+h], fill=(8,20,14), outline=(150,150,160), width=8)
def d2(t, lt, dur):
    im, d = base((6,6,14), (30,20,30))
    im = cone(im, 270, 720, 220, (20,50,36), 300); d = ImageDraw.Draw(im)
    monitor(d, 120, 360, 300, 210)
    for k in range(int(min(lt/dur, 1)*9)+1):
        d.rectangle([140, 382+k*20, 140 + (k*67 % 190) + 60, 390+k*20], fill=(90,255,120))
    d.rectangle([60, 640, 480, 668], fill=(90,60,40)); person(d, 270, 800, t, 10, (60,60,90))
    big(d, 200, "FREE MOD", 50, (255,230,0))
    return im
def plan(t, k, label):
    im, d = base((8,30,70), (10,50,100))
    for x in range(0, W, 30): d.line([(x, 74), (x, H)], fill=(30,70,130))
    for y in range(74, H, 30): d.line([(0, y), (W, y)], fill=(30,70,130))
    path = [(70,640),(70,470),(180,470),(180,360),(330,360),(330,300),(470,300),(470,520),(370,520),(370,640),(250,640),(250,560),(160,560),(160,640),(70,640)]
    n = k*(len(path)-1)
    for j in range(len(path)-1):
        f = max(0, min(1, n-j))
        if f > 0:
            (x0,y0),(x1,y1) = path[j], path[j+1]
            d.line([(x0,y0), (x0+(x1-x0)*f, y0+(y1-y0)*f)], fill=(255,255,255), width=9)
            if f < 1: d.ellipse([x0+(x1-x0)*f-12, y0+(y1-y0)*f-12, x0+(x1-x0)*f+12, y0+(y1-y0)*f+12], fill=(255,230,0))
    big(d, 200, label, 40, (255,230,0))
    return im
def d3(t, lt, dur): return plan(t, min(1, lt/(dur*0.9)), "DAVE JOHNSTON")
def d4(t, lt, dur):
    im, d = arena(t); crate(d, 40, 760, 90); crate(d, 130, 760, 90); crate(d, 85, 670); crate(d, 400, 760, 110)
    person(d, 270, 760, t, 8, (60,70,60))
    big(d, 190, "DUST 2", 70, (255,255,255)); big(d, 290, "2001", 54, (255,230,0))
    return im
def d5(t, lt, dur):
    im, d = arena(t)
    for k in range(14):
        x = (k*83 + t*(70 if k % 2 else -70)) % (W+80) - 40
        person(d, x, 790 + (k % 3)*30, t+k, 6, (60,70,60) if k % 2 else (150,60,40), True)
    big(d, 200, "20+ YEARS", 48, (255,255,255)); big(d, 265, "STILL PLAYED", 36, (255,230,0))
    return im
def d6(t, lt, dur):
    im, d = arena(t)
    d.rectangle([0, 74, 269, 760], outline=(60,160,255), width=10); d.rectangle([271, 74, W, 760], outline=(255,120,40), width=10)
    bl = int(t*4) % 2
    d.rectangle([30, 330, 240, 480], fill=(20,60,130) if bl else (10,30,70)); d.rectangle([300, 330, 510, 480], fill=(70,30,10) if bl else (150,70,20))
    for x, a, b in ((135, "LONG", "A"), (405, "RUSH", "B")):
        for y, s, sz in ((350, a, 30), (400, b, 56)):
            d.text((x - d.textlength(s, font=font(sz))/2, y), s, font=font(sz), fill=(255,255,255))
    person(d, 270, 760, t, 9, (60,70,60))
    big(d, 200, "YOUR CALL", 40, (255,230,0))
    return im

def sc(draw, *shots): return {"draw": draw, "shots": list(shots)}
EPISODES = {
 "31_roblox_oof": dict(no=13, dust=(255,190,190), fog=[(255,170,110)],
   lines=["The Roblox oof was not made for Roblox.", "For years, you heard it every time you died.",
          "*But it was first made for a different game.", "A game called Messiah, from the year 2000.",
          "*In 2022, Roblox replaced it.", "Do you miss the old oof?"],
   scenes=[sc(o1, (0,270,480,1.0,1.15), (.55,270,660,2.0,2.2)), sc(o2, (0,270,520,1.0,1.15)),
           sc(o3, (0,270,450,1.3,1.0)), sc(o4, (0,270,480,1.0,1.12)), sc(o5, (0,270,430,1.0,1.1)),
           sc(o6, (0,270,640,1.5,1.0))]),
 "36_among_us": dict(no=14, dust=(180,190,255), fog=[(255,170,110)],
   lines=["This game was almost dead.", "Among Us came out in 2018, and almost nobody played it.",
          "*Then, in 2020, big streamers found it.", "And suddenly, the whole world was playing.",
          "Who was always sus in your group?"],
   scenes=[sc(a1, (0,100,520,2.2,2.0), (.5,270,480,1.0,1.05)), sc(a2, (0,270,480,1.0,1.18)),
           sc(a3, (0,270,500,1.2,1.0)), sc(a4, (0,270,620,1.7,1.0)), sc(a5, (0,270,520,1.0,1.1))]),
 "15_smb3_stage": dict(no=15, dust=(255,220,150), fog=[(255,170,110)],
   lines=["Super Mario Bros. 3 is secretly a stage play.", "Look closely. It starts with a curtain going up.",
          "Platforms are bolted to the background. Some hang from strings.", "And at the end of a level, Mario walks off into the dark.",
          "*Backstage.", "Years later, Miyamoto confirmed it. It was all a show."],
   scenes=[sc(s1, (0,270,480,1.0,1.1)), sc(s2, (0,270,450,1.15,1.0), (.6,270,660,1.9,2.1)),
           sc(s3, (0,160,500,2.0,1.8), (.5,330,380,1.7,1.5)), sc(s4, (0,270,620,1.3,1.6)),
           sc(s5, (0,270,520,1.35,1.0)), sc(s6, (0,270,520,1.2,1.0))]),
 "35_dust2": dict(no=16, dust=(255,215,150), fog=[(255,170,110)],
   lines=["One of the most famous maps ever was made by a fan.", "Counter-Strike itself started as a free mod.",
          "A fan named Dave Johnston built a map called Dust.", "*Then he made a second one. Dust 2.",
          "More than twenty years later, people still play it.", "So. Long A, or rush B?"],
   scenes=[sc(d1, (0,270,480,1.0,1.12), (.55,270,690,2.0,2.2)), sc(d2, (0,270,480,1.3,1.05)),
           sc(d3, (0,270,470,1.2,1.0)), sc(d4, (0,270,580,1.6,1.0)), sc(d5, (0,270,520,1.0,1.15)),
           sc(d6, (0,270,480,1.0,1.08))]),
}
if __name__ == "__main__":
    render(EPISODES[sys.argv[1]], sys.argv[2])
