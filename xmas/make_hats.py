"""Builds xmas/girl-dice.png and xmas/girl-cheer.png: the original art with a Santa hat.

The page fades these pictures with a CSS radial mask. It is baked into the art here,
before the hat is added, so the hat stays solid. Run from the project folder:
    python3 xmas/make_hats.py

The hat is drawn as SVG and rendered with headless Chrome: velvet cloth with soft light and creases,
a fluffy fur brim built from overlapping tufts, a pompom, and a soft shadow cast on the hair.
"""
import math, pathlib, random, re, subprocess, tempfile
from PIL import Image, ImageChops

CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'

# Each hat is drawn in the picture's own pixel coordinates.
#   cone: the red cloth; fold: the darker half in shade; light: where the light catches the cloth;
#   creases: folds in the cloth; brim: centre line of the white fur; pom: pompom (x, y, radius)
HATS = {
    # Both brims follow the top of the head: from one side of the hairline, over the crown, to the other.
    # girl-dice: upright cone, drawn at full size and then scaled by `scale` around the middle of the brim
    # and moved by `shift`. Its tip is above the original picture, so the canvas grows upward by `pad`
    # pixels (effects.js moves the hand-held die by the same amount).
    'girl-dice': dict(
        pad=340, scale=0.86, anchor=(541, 200), shift=(-50, -30),
        cone='M228 190 C270 40 440 -150 530 -292 C542 -308 566 -306 574 -290 C650 -150 810 30 868 196 C720 36 350 66 228 190 Z',
        fold='M552 -296 C640 -150 800 30 862 192 C760 120 640 98 560 92 C580 -40 575 -170 552 -296 Z',
        light='M508 -214 C462 -120 384 -14 318 96',
        creases=['M548 -250 C566 -120 628 20 716 150', 'M522 -236 C498 -110 438 6 372 120', 'M536 -150 C560 -40 600 40 640 100'],
        brim='M205 198 C350 60 720 30 878 205', width=100, pom=(552, -296, 56)),
    # girl-cheer: no room above her head, so the tip folds over to the right
    'girl-cheer': dict(
        pad=0, scale=1, anchor=(0, 0), shift=(0, 0),
        cone='M140 140 C150 52 240 6 340 10 C450 14 540 66 566 168 C570 204 548 218 536 192 C516 146 490 126 462 134 C360 92 245 94 140 140 Z',
        fold='M350 28 C430 40 494 78 520 146 C482 98 420 76 350 66 Z',
        light='M170 112 C205 66 262 34 326 28',
        creases=['M300 26 C326 50 336 84 328 112', 'M420 34 C446 62 452 98 442 126', 'M214 70 C226 92 228 112 222 128'],
        brim='M138 146 C225 82 360 76 472 140', width=52, pom=(516, 226, 38)),
}


def cubic(pts, t):
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = pts
    u = 1 - t
    x = u**3 * x0 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t**3 * x3
    y = u**3 * y0 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t**3 * y3
    dx = 3 * u * u * (x1 - x0) + 6 * u * t * (x2 - x1) + 3 * t * t * (x3 - x2)
    dy = 3 * u * u * (y1 - y0) + 6 * u * t * (y2 - y1) + 3 * t * t * (y3 - y2)
    return x, y, dx, dy


def fur(brim, bw, rng):
    """Tufts along the brim's centre line: shade, body, highlight, a fluffy edge and loose hairs."""
    n = [float(v) for v in re.findall(r'-?\d+\.?\d*', brim)]
    pts = [(n[0], n[1]), (n[2], n[3]), (n[4], n[5]), (n[6], n[7])]
    length = sum(math.dist(cubic(pts, i / 200)[:2], cubic(pts, (i + 1) / 200)[:2]) for i in range(200))
    count = int(length / (bw * 0.15)) + 1
    shade, body, light, edge_hi, edge_lo, hairs = [], [], [], [], [], []
    for i in range(count + 1):
        t = i / count
        x, y, dx, dy = cubic(pts, t)
        d = math.hypot(dx, dy)
        ux, uy = dy / d, -dx / d                      # unit vector pointing up, away from the head
        r = bw / 2 * (0.86 + 0.14 * math.sin(math.pi * t))
        shade.append(f'<circle cx="{x - ux * r * .1:.1f}" cy="{y - uy * r * .1:.1f}" r="{r * 1.02:.1f}" fill="#c9aab8"/>')
        body.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * .93:.1f}" fill="#f2e4ea"/>')
        light.append(f'<circle cx="{x + ux * r * .3:.1f}" cy="{y + uy * r * .3:.1f}" r="{r * .6:.1f}" fill="#fff" opacity=".9"/>')
        for side in (1, -1):
            for _ in range(2):
                s = rng.uniform(.8, 1.02) * side
                al = rng.uniform(-.5, .5) * r * .5
                cx, cy = x + ux * s * r + dx / d * al, y + uy * s * r + dy / d * al
                rr = r * rng.uniform(.26, .42)
                (edge_hi if side == 1 else edge_lo).append(
                    f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rr:.1f}" fill="{"#f8eef2" if side == 1 else "#dcc3cf"}"/>')
            for _ in range(3):
                s = side * r * rng.uniform(.8, 1.0)
                al = rng.uniform(-.6, .6) * r * .5
                x0, y0 = x + ux * s + dx / d * al, y + uy * s + dy / d * al
                a = math.atan2(uy * side, ux * side) + rng.uniform(-.7, .7)
                ln = r * rng.uniform(.25, .5)
                hairs.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x0 + math.cos(a) * ln:.1f}" y2="{y0 + math.sin(a) * ln:.1f}" '
                             f'stroke="{"#fff" if side == 1 else "#e6d2db"}" stroke-width="2.2" stroke-linecap="round" opacity=".75"/>')
    return ''.join(shade + edge_lo + body + edge_hi + light + hairs)


def pompom(px, py, r, rng):
    parts = [f'<circle cx="{px}" cy="{py}" r="{r + 3}" fill="#c9aab8"/>']
    for i in range(16):
        a = i / 16 * 2 * math.pi + rng.uniform(-.15, .15)
        parts.append(f'<circle cx="{px + math.cos(a) * r * .74:.1f}" cy="{py + math.sin(a) * r * .74:.1f}" r="{r * rng.uniform(.36, .46):.1f}" fill="#eddde4"/>')
    parts.append(f'<circle cx="{px}" cy="{py}" r="{r * .84}" fill="#f4e8ed"/>')
    parts.append(f'<circle cx="{px - r * .2}" cy="{py - r * .25}" r="{r * .52}" fill="#fff" opacity=".95"/>')
    for _ in range(46):
        a = rng.uniform(0, 2 * math.pi)
        r0, r1 = r * rng.uniform(.82, .98), r * rng.uniform(1.02, 1.22)
        parts.append(f'<line x1="{px + math.cos(a) * r0:.1f}" y1="{py + math.sin(a) * r0:.1f}" x2="{px + math.cos(a) * r1:.1f}" y2="{py + math.sin(a) * r1:.1f}" '
                     f'stroke="#fff" stroke-width="2.2" stroke-linecap="round" opacity=".8"/>')
    return ''.join(parts)


def svg(w, h, hat, shadow_only=False):
    bw, (px, py, r), pad = hat['width'], hat['pom'], hat['pad']
    k, (ax, ay), (dx, dy) = hat['scale'], hat['anchor'], hat['shift']
    rng = random.Random(7)
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h + pad}" viewBox="0 0 {w} {h + pad}">'
            f'<defs>'
            f'<linearGradient id="cloth" x1="0" y1="0" x2="1" y2="0.35">'
            f'<stop offset="0" stop-color="#ff5468"/><stop offset=".3" stop-color="#ec2140"/>'
            f'<stop offset=".65" stop-color="#cf1331"/><stop offset="1" stop-color="#a30a22"/></linearGradient>'
            f'<linearGradient id="rim" x1="0" y1="0" x2="1" y2="0.3">'
            f'<stop offset="0" stop-color="#ffa3ae"/><stop offset=".45" stop-color="#d4142f"/><stop offset="1" stop-color="#5a0312"/></linearGradient>'
            f'<clipPath id="coneClip"><path d="{hat["cone"]}"/></clipPath>'
            f'<filter id="fur" x="-20%" y="-30%" width="140%" height="160%">'
            f'<feTurbulence type="fractalNoise" baseFrequency="0.07" numOctaves="2" seed="4"/>'
            f'<feDisplacementMap in="SourceGraphic" scale="{bw * .14:.1f}" xChannelSelector="R" yChannelSelector="G"/></filter>'
            f'<filter id="velvet" x="0" y="0" width="100%" height="100%">'
            f'<feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed="9"/>'
            f'<feColorMatrix type="matrix" values="0 0 0 0 .2  0 0 0 0 0  0 0 0 0 .05  0 0 0 .9 -.28"/></filter>'
            f'<filter id="soft{int(bw)}" x="-30%" y="-60%" width="160%" height="220%"><feGaussianBlur stdDeviation="{bw * .16:.1f}"/></filter>'
            f'<filter id="blur12" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="12"/></filter>'
            f'<filter id="blur6" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="7"/></filter>'
            f'<filter id="blur1" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="1.1"/></filter>'
            f'</defs>'
            f'<g transform="translate(0 {pad}) translate({dx} {dy}) translate({ax} {ay}) scale({k}) translate({-ax} {-ay})">')
    if shadow_only:
        # shade cast by the brim on the hair (the page clips it to the girl)
        return (head + f'<path d="{hat["brim"]}" fill="none" stroke="#25051a" stroke-width="{bw * 1.05}" stroke-linecap="round" '
                f'transform="translate(0 {bw * .3})" filter="url(#soft{int(bw)})" opacity=".55"/></g></svg>')
    cloth = (
        f'<path d="{hat["cone"]}" fill="url(#cloth)"/>'
        f'<g clip-path="url(#coneClip)">'
        f'<path d="{hat["fold"]}" fill="#7d0519" filter="url(#blur6)" opacity=".34"/>'
        f'<path d="{hat["light"]}" fill="none" stroke="#ff9aa6" stroke-width="{bw * .34:.0f}" stroke-linecap="round" filter="url(#blur12)" opacity=".6"/>'
        + ''.join(f'<path d="{c}" fill="none" stroke="#5c0214" stroke-width="5" stroke-linecap="round" filter="url(#blur1)" opacity=".42"/>' for c in hat['creases'])
        + f'<path d="{hat["brim"]}" fill="none" stroke="#6e0414" stroke-width="{bw * .9:.0f}" transform="translate(0 {-bw * .34:.0f})" filter="url(#blur12)" opacity=".5"/>'
        f'<rect x="-200" y="-700" width="{w + 400}" height="{h + 1200}" filter="url(#velvet)" opacity=".3"/>'
        f'</g>'
        f'<path d="{hat["cone"]}" fill="none" stroke="url(#rim)" stroke-width="4" stroke-linejoin="round"/>'
    )
    trim = f'<g filter="url(#fur)">{fur(hat["brim"], bw, rng)}{pompom(px, py, r, rng)}</g>'
    return head + cloth + trim + '</g></svg>'


def edge_fade(w, h):
    """The page's radial-gradient(closest-side, #000 72%, transparent 100%) as an alpha channel."""
    n = 400
    m = Image.new('L', (n, n))
    m.putdata([round(255 * min(1, max(0, (1 - math.hypot((x + .5) / n * 2 - 1, (y + .5) / n * 2 - 1)) / 0.28)))
               for y in range(n) for x in range(n)])
    return m.resize((w, h), Image.LANCZOS)


def render(tmp, name, text, w, h):
    path = tmp / f'{name}.svg'
    path.write_text(text)
    subprocess.run([CHROME, '--headless=new', f'--user-data-dir={tmp}/chrome', '--hide-scrollbars',
                    '--default-background-color=00000000', f'--window-size={w},{h}',
                    f'--screenshot={tmp}/{name}.png', path.as_uri()],
                   check=True, capture_output=True, timeout=90)
    return Image.open(tmp / f'{name}.png').convert('RGBA').crop((0, 0, w, h))


with tempfile.TemporaryDirectory() as tmp:
    tmp = pathlib.Path(tmp)
    for name, hat in HATS.items():
        girl = Image.open(f'base/{name}.png').convert('RGBA')
        w, h = girl.size
        girl.putalpha(ImageChops.multiply(girl.getchannel('A'), edge_fade(w, h)))
        pad = hat['pad']
        if pad:
            tall = Image.new('RGBA', (w, h + pad), (0, 0, 0, 0))
            tall.paste(girl, (0, pad))
            girl = tall
        shadow = render(tmp, name + '-shadow', svg(w, h, hat, shadow_only=True), w, h + pad)
        shadow.putalpha(ImageChops.multiply(shadow.getchannel('A'), girl.getchannel('A')))  # only on her
        girl.alpha_composite(shadow)
        girl.alpha_composite(render(tmp, name, svg(w, h, hat), w, h + pad))
        girl.save(f'xmas/{name}.png', optimize=True)
        print('wrote', f'xmas/{name}.png', girl.size)
