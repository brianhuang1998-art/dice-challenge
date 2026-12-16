"""Builds xmas/girl-dice.png and xmas/girl-cheer.png: the original art with a Santa hat.

Run from the project folder:
    python3 xmas/make_hats.py            # writes into xmas/
    python3 xmas/make_hats.py some/dir   # writes into some/dir, to look at first

Both girls wear the same hat: a floppy, cel-shaded one drawn as SVG (rendered with headless Chrome) in girl-dice's
pixel coordinates, then fitted to each head. Locks of the girl's own hair are pasted back over the fur.
The page's radial edge fade is baked into the art here, before the hat is added, so the hat stays solid.
"""
import math, pathlib, random, subprocess, sys, tempfile
from PIL import Image, ImageChops, ImageDraw, ImageFilter
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'xmas')

# pad: pixels added above the picture to make room for the hat. If it changes, also change HAT_PAD in effects.js
#   (girl-dice: the hand-held die) or CHEER_PAD in prize-xmas.html (girl-cheer: the speech bubble).
# fit: (x, y, scale x, scale y) taking the hat's coordinates to the picture's; a negative scale x mirrors the hat
# drop: how much longer the hanging tip is, in hat coordinates
# front: outline in the original picture of something that stays in front of the hat
HATS = {
    'girl-dice':  dict(pad=340, fit=(0, 0, 1, 1), drop=0, front=[]),
    'girl-cheer': dict(pad=160, fit=(342 + 520 * .63, 38, -.63, .68), drop=120,
                       front=[(145, 167), (165, 219), (215, 241), (167, 274), (142, 309), (120, 271), (77, 246), (119, 218)]),
}
LINE = '#5a0a26'

def cubic(p, t):
    u = 1 - t
    f = lambda i: u**3*p[0][i] + 3*u*u*t*p[1][i] + 3*u*t*t*p[2][i] + t**3*p[3][i]
    d = lambda i: 3*u*u*(p[1][i]-p[0][i]) + 6*u*t*(p[2][i]-p[1][i]) + 3*t*t*(p[3][i]-p[2][i])
    return f(0), f(1), d(0), d(1)

BRIM = [(198, 172), (320, 5), (690, -20), (872, 232)]
def half(t):  # thick in the middle, thinner where it wraps behind the head
    return 27 + 31 * math.sin(math.pi * t) ** .6

def brim_path():
    rng = random.Random(5)
    def edge(side, ts):
        r = []
        for t in ts:
            x, y, dx, dy = cubic(BRIM, t); d = math.hypot(dx, dy)
            r.append((x + side*dy/d*half(t), y - side*dx/d*half(t)))
        return r
    n = 15
    up = edge(1, [i/n for i in range(n+1)]); lo = edge(-1, [1 - i/n for i in range(n+1)])
    pts = up + lo + [up[0]]
    s = f'M{pts[0][0]:.1f} {pts[0][1]:.1f}'
    for a, b in zip(pts, pts[1:]):
        dx, dy = b[0]-a[0], b[1]-a[1]; k = rng.uniform(.38, .62)
        s += f' Q{a[0]+dx/2+dy*k:.1f} {a[1]+dy/2-dx*k:.1f} {b[0]:.1f} {b[1]:.1f}'
    return s + ' Z'

def puff(cx, cy, r, n=13):
    rng = random.Random(3)
    pts = [(cx+math.cos(i/n*2*math.pi)*r, cy+math.sin(i/n*2*math.pi)*r) for i in range(n+1)]
    s = f'M{pts[0][0]:.1f} {pts[0][1]:.1f}'
    for a, b in zip(pts, pts[1:]):
        dx, dy = b[0]-a[0], b[1]-a[1]; k = rng.uniform(.42, .7)
        s += f' Q{a[0]+dx/2+dy*k:.1f} {a[1]+dy/2-dx*k:.1f} {b[0]:.1f} {b[1]:.1f}'
    return s + ' Z'

def doc(body, W, H, pad, fit, CONE, brim, pom):
    x, y, sx, sy = fit
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"><defs>'
      f'<clipPath id="c"><path d="{CONE}"/></clipPath><clipPath id="b"><path d="{brim}"/></clipPath><clipPath id="p"><path d="{pom}"/></clipPath>'
      '<filter id="soft" x="-30%" y="-60%" width="160%" height="220%"><feGaussianBlur stdDeviation="14"/></filter>'
      f'</defs><g transform="translate({x} {y + pad}) scale({sx} {sy})">{body}</g></svg>')

def shapes(drop):
    y = 350 + drop
    if drop:  # a long tip needs its own curves, or it thins to a string: it bells outward and stays wide
        outer, foot, inner, pom_x = f'C962 60 1000 270 972 {y}', 882, 'C862 340 880 205 848 118', 926
        dark = f'M812 -5 C880 55 930 210 918 {y+10} L868 {y+10} C868 290 868 140 812 60 C780 25 750 5 705 -5 C750 -25 785 -25 812 -5Z'
        rim = f'C952 60 988 270 964 {y-5}'
    else:
        outer, foot, inner, pom_x = f'C948 70 958 200 934 {y}', 894, 'C898 250 878 165 848 118', 910
        dark = f'M812 -5 C868 55 896 140 896 {y+10} L860 {y+10} C872 205 862 120 812 60 C780 25 750 5 705 -5 C750 -25 785 -25 812 -5Z'
        rim = f'C945 70 955 200 932 {y-5}'
    CONE = f'M218 140 C205 -30 330 -205 530 -222 C690 -236 835 -165 905 -20 {outer} L{foot} {y} {inner} C852 155 856 185 860 215 C690 30 370 10 218 140 Z'
    brim, pom = brim_path(), puff(pom_x, 330 + drop, 48)
    cloth = f'''<g transform="translate(0 120) scale(1 .93) translate(0 -120)"><path d="{CONE}" fill="#e3263f"/>
<g clip-path="url(#c)">
 <path d="M640 -235 C790 -200 900 -90 975 40 L1010 {370+drop} L880 {370+drop} C905 190 890 80 815 0 C760 -60 700 -110 600 -130 C640 -160 655 -195 640 -235Z" fill="#b01034"/>
 <path d="{dark}" fill="#790a2d"/>
 <path d="M205 150 C380 25 680 35 870 220 L880 130 C690 -55 380 -70 215 75Z" fill="#a80f32"/>
 <path d="M455 -75 C520 -105 600 -110 675 -88 C600 -78 540 -58 490 -25 C485 -45 472 -62 455 -75Z" fill="#a80f32"/>
 <path d="M300 -5 C335 -45 385 -70 430 -76 C390 -45 355 -10 335 35 C326 18 314 5 300 -5Z" fill="#b01034"/>
 <path d="M262 30 C285 -80 370 -160 485 -185 C390 -135 320 -60 298 30 C286 22 274 22 262 30Z" fill="#ff6274"/>
 <path d="M520 -196 C585 -205 640 -195 690 -172 C630 -180 575 -178 528 -168Z" fill="#ff6274"/>
</g>
<path d="M600 -130 C690 -115 770 -70 828 15" fill="none" stroke="{LINE}" stroke-width="4" stroke-linecap="round"/>
<path d="M490 -25 C540 -60 605 -82 680 -88" fill="none" stroke="{LINE}" stroke-width="3" stroke-linecap="round"/>
<path d="M335 35 C355 -10 390 -48 432 -76" fill="none" stroke="{LINE}" stroke-width="3" stroke-linecap="round"/>
<path d="{CONE}" fill="none" stroke="{LINE}" stroke-width="5" stroke-linejoin="round"/>
<g clip-path="url(#c)"><path d="M690 -207 C800 -170 870 -100 905 -20 {rim}" fill="none" stroke="#ff8fb6" stroke-width="9" stroke-linecap="round"/></g></g>'''

    fur = f'''<path d="{brim}" fill="#fff8fb"/>
<g clip-path="url(#b)">
 <path d="M150 205 C195 165 215 160 250 135 Q275 150 295 105 Q330 125 355 88 Q390 112 425 80 Q460 108 500 80 Q540 112 578 92 Q615 128 655 112 Q690 150 725 145 Q755 185 795 185 Q820 225 900 240 L920 330 L130 330Z" fill="#e6cbe9"/>
 <path d="M160 230 C330 75 700 55 900 280 L920 340 L130 340Z" fill="#cda6d6"/>
 <path d="M330 30 q22 -20 42 -5 M520 2 q25 -16 46 2 M690 62 q26 -6 40 18" fill="none" stroke="#e6cbe9" stroke-width="7" stroke-linecap="round"/>
</g>
<path d="{brim}" fill="none" stroke="#86456f" stroke-width="3.6" stroke-linejoin="round"/>
<path d="{pom}" fill="#fff8fb"/>
<g clip-path="url(#p)"><path d="M850 {340+drop} Q875 {365+drop} 900 {345+drop} Q925 {368+drop} 945 {335+drop} Q960 {330+drop} 975 {310+drop} L980 {400+drop} L840 {400+drop}Z" fill="#e6cbe9"/><path d="M860 {372+drop} Q915 {395+drop} 970 {350+drop} L980 {410+drop} L850 {410+drop}Z" fill="#cda6d6"/></g>
<path d="{pom}" fill="none" stroke="#86456f" stroke-width="3.6" stroke-linejoin="round"/>'''

    shadow = f'''<g filter="url(#soft)" opacity=".34"><path d="M205 215 C330 55 690 30 865 275" fill="none" stroke="#3b0830" stroke-width="84" stroke-linecap="round"/><circle cx="890" cy="{355+drop}" r="48" fill="#3b0830"/></g>'''

    return CONE, brim, pom, cloth, fur, shadow

def render(tmp, name, text, W, H):
    p = tmp / f'{name}.svg'; p.write_text(text)
    subprocess.run([CHROME, '--headless=new', f'--user-data-dir={tmp}/chrome', '--hide-scrollbars', '--default-background-color=00000000',
                    f'--window-size={W},{H}', f'--screenshot={tmp}/{name}.png', p.as_uri()], check=True, capture_output=True, timeout=90)
    return Image.open(tmp / f'{name}.png').convert('RGBA').crop((0, 0, W, H))

def edge_fade(w, h):
    n = 400; m = Image.new('L', (n, n))
    m.putdata([round(255 * min(1, max(0, (1 - math.hypot((x+.5)/n*2-1, (y+.5)/n*2-1)) / 0.28))) for y in range(n) for x in range(n)])
    return m.resize((w, h), Image.LANCZOS)

# locks of her own hair lying over the fur: (root left, root right, tip)
LOCKS = [((196,235),(246,215),(243,128)), ((240,215),(272,196),(292,118)),
         ((418,150),(458,148),(428,76)), ((452,150),(482,150),(470,92)),
         ((760,250),(800,265),(762,150)), ((795,270),(850,300),(818,166)), ((842,300),(880,310),(862,205))]
def lock_mask(W, H, pad, fit):
    fx, fy, sx, sy = fit
    s = 3; m = Image.new('L', (W*s, H*s), 0); d = ImageDraw.Draw(m)
    for a, b, c in LOCKS:
        def q(p0, p1, bend):
            mx, my = (p0[0]+p1[0])/2 + bend, (p0[1]+p1[1])/2
            return [((1-t)**2*p0[0]+2*(1-t)*t*mx+t*t*p1[0], (1-t)**2*p0[1]+2*(1-t)*t*my+t*t*p1[1]) for t in [i/20 for i in range(21)]]
        bend = -9 if c[0] < 500 else 9
        poly = q(a, c, bend) + q(c, b, bend)
        d.polygon([((fx+x*sx)*s, (fy+y*sy+pad)*s) for x, y in poly], fill=255)
    return m.resize((W, H), Image.LANCZOS)

# The die painted in girl-dice's hand is repainted as the Christmas die: white, gold edges, red pips, and a snowflake
# instead of the heart. Points are in a 4x view of the original picture starting at (90, 520); her fingers stay as drawn.
def christmas_die(src):
    ox, oy, z, S = 90, 520, 4, 4
    w, h = 255, 250
    outline = [(50,320),(70,290),(150,205),(190,170),(300,80),(400,25),(450,8),(490,12),(560,40),(640,68),(690,88),(790,125),
               (822,150),(840,185),(880,270),(920,400),(955,520),(972,590),(968,630),(950,655),(880,730),(800,800),(700,885),
               (640,940),(600,970),(560,980),(500,962),(400,925),(300,878),(240,845),(210,805),(185,760),(150,670),(110,540),
               (80,430),(55,365)]
    big = lambda pts: [(x / z * S, y / z * S) for x, y in pts]
    small = lambda im: im.resize((w, h), Image.LANCZOS)
    m = Image.new('L', (w * S, h * S)); ImageDraw.Draw(m).polygon(big(outline), fill=255)
    mask = small(m)
    crop = src.crop((ox, oy, ox + w, oy + h))
    rgb = crop.convert('RGB')
    hue, sat, val = rgb.convert('HSV').split()
    strong = sat.point(lambda v: 255 if v > 85 else 0)  # pips and heart
    heart = Image.new('L', (w, h)); ImageDraw.Draw(heart).ellipse((76, 38, 145, 96), fill=255)
    heart = ImageChops.multiply(sat.point(lambda v: 255 if v > 22 else 0), heart).filter(ImageFilter.MaxFilter(7))
    body = Image.merge('HSV', (hue.point(lambda _: 28), sat.point(lambda v: v // 4), val)).convert('RGB')
    pips = Image.merge('HSV', (hue.point(lambda _: 250), sat.point(lambda v: min(255, v + 25)), val.point(lambda v: v * 74 // 100))).convert('RGB')
    die = Image.composite(pips, body, strong.filter(ImageFilter.GaussianBlur(.6)))
    die = Image.composite(Image.new('RGB', (w, h), (254, 250, 246)), die, heart.filter(ImageFilter.GaussianBlur(1.5)))
    deco = Image.new('RGBA', (w * S, h * S)); d = ImageDraw.Draw(deco)
    gold = (212, 164, 62, 255)
    d.line(big(outline + outline[:2]), fill=gold, width=5 * S, joint='curve')
    for edge in ([(62,320),(250,395),(440,470)], [(440,470),(630,320),(822,152)], [(440,470),(510,710),(588,955)]):
        d.line(big(edge), fill=(222, 182, 96, 220), width=int(2.6 * S), joint='curve')
    c, u, v = (445, 240), (202, -147), (190, 78)  # snowflake centre and the top face's two half-axes
    at = lambda a, b: (c[0] + a * u[0] + b * v[0], c[1] + a * u[1] + b * v[1])
    r = .5
    for i in range(6):
        t = math.pi * i / 3 + math.pi / 6
        pt = lambda k, off=0: (k * math.cos(t) * r + off * math.cos(t + math.pi/2) * r, k * math.sin(t) * r + off * math.sin(t + math.pi/2) * r)
        lines = [[pt(0), pt(1)]] + [[pt(k), (pt(k)[0] + .3 * r * math.cos(t + s * .9), pt(k)[1] + .3 * r * math.sin(t + s * .9))] for k in (.55,) for s in (-1, 1)]
        for ln in lines:
            d.line(big([at(*q) for q in ln]), fill=(176, 22, 48, 255), width=int(3.4 * S), joint='curve')
    die = die.convert('RGBA'); die.alpha_composite(small(deco))
    out = Image.composite(die.convert('RGB'), rgb, mask).convert('RGBA'); out.putalpha(crop.getchannel('A'))
    res = src.copy(); res.paste(out, (ox, oy))
    return res

with tempfile.TemporaryDirectory() as t:
    t = pathlib.Path(t)
    for name, hat in HATS.items():
        pad, fit = hat['pad'], hat['fit']
        CONE, brim, pom, cloth, fur, shadow = shapes(hat['drop'])
        src = Image.open(f'base/{name}.png').convert('RGBA')
        if name == 'girl-dice':
            src = christmas_die(src)
        W, H0 = src.size; H = H0 + pad
        faded = src.copy(); faded.putalpha(ImageChops.multiply(src.getchannel('A'), edge_fade(W, H0)))
        girl = Image.new('RGBA', (W, H)); girl.paste(faded, (0, pad))
        sh = render(t, name + '-shadow', doc(shadow, W, H, pad, fit, CONE, brim, pom), W, H)
        sh.putalpha(ImageChops.multiply(sh.getchannel('A'), girl.getchannel('A')))  # only on her
        hair = Image.new('RGBA', (W, H)); hair.paste(src, (0, pad))
        hair.putalpha(ImageChops.multiply(lock_mask(W, H, pad, fit), hair.getchannel('A')))
        girl.alpha_composite(sh)
        girl.alpha_composite(render(t, name, doc(cloth + fur, W, H, pad, fit, CONE, brim, pom), W, H))
        girl.alpha_composite(hair)
        if hat['front']:
            m = Image.new('L', (W * 3, H * 3))
            ImageDraw.Draw(m).polygon([(x * 3, (y + pad) * 3) for x, y in hat['front']], fill=255)
            top = Image.new('RGBA', (W, H)); top.paste(src, (0, pad))
            top.putalpha(ImageChops.multiply(m.resize((W, H), Image.LANCZOS), top.getchannel('A')))
            girl.alpha_composite(top)
        girl.save(out / f'{name}.png', optimize=True)
        print('wrote', out / f'{name}.png', girl.size)
