"""Builds xmas/girl-dice.png and xmas/girl-cheer.png: the original art with a Santa hat.

The page fades these pictures with a CSS radial mask. It is baked into the art here,
before the hat is added, so the hat stays solid. Run from the project folder:
    python3 xmas/make_hats.py
"""
import math, pathlib, subprocess, tempfile
from PIL import Image, ImageChops

CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'

# Each hat is drawn in the picture's own pixel coordinates.
#   cone: the red cloth; fold: the darker crease; brim: centre line of the white fur
HATS = {
    # Both brims follow the top of the head: from one side of the hairline, over the crown, to the other.
    # girl-dice: upright cone, drawn at full size and then scaled by `scale` around the middle of the brim.
    # Its tip is above the original picture, so the canvas grows upward by `pad` pixels (effects.js moves
    # the hand-held die by the same amount).
    'girl-dice': dict(
        pad=300, scale=0.78, anchor=(541, 200),
        cone='M228 190 C270 40 440 -150 530 -292 C542 -308 566 -306 574 -290 C650 -150 810 30 868 196 C720 36 350 66 228 190 Z',
        fold='M552 -296 C640 -150 800 30 862 192 C760 120 640 98 560 92 C580 -40 575 -170 552 -296 Z',
        brim='M205 198 C350 60 720 30 878 205', width=100, pom=(552, -296, 56)),
    # girl-cheer: no room above her head, so the tip folds over to the right
    'girl-cheer': dict(
        pad=0, scale=1, anchor=(0, 0),
        cone='M140 140 C150 52 240 6 340 10 C450 14 540 66 566 168 C570 204 548 218 536 192 C516 146 490 126 462 134 C360 92 245 94 140 140 Z',
        fold='M350 28 C430 40 494 78 520 146 C482 98 420 76 350 66 Z',
        brim='M138 146 C225 82 360 76 472 140', width=52, pom=(516, 226, 38)),
}

def svg(w, h, hat):
    bw, (px, py, r), pad = hat['width'], hat['pom'], hat['pad']
    k, (ax, ay) = hat['scale'], hat['anchor']
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h + pad}" viewBox="0 0 {w} {h + pad}">
<defs>
  <linearGradient id="red" x1="0" y1="0" x2="0.6" y2="1">
    <stop offset="0" stop-color="#ff4a5c"/><stop offset="0.5" stop-color="#d3102f"/><stop offset="1" stop-color="#8c0520"/>
  </linearGradient>
  <filter id="fur" x="-30%" y="-30%" width="160%" height="160%">
    <feTurbulence type="fractalNoise" baseFrequency="0.09" numOctaves="3" seed="4"/>
    <feDisplacementMap in="SourceGraphic" scale="{bw * 0.3}" xChannelSelector="R" yChannelSelector="G"/>
  </filter>
</defs>
<g transform="translate(0 {pad}) translate({ax} {ay}) scale({k}) translate({-ax} {-ay})">
<path d="{hat['cone']}" fill="url(#red)" stroke="#5c0214" stroke-width="5" stroke-linejoin="round"/>
<path d="{hat['fold']}" fill="#7d031b" opacity="0.55"/>
<g filter="url(#fur)" fill="none" stroke-linecap="round">
  <path d="{hat['brim']}" stroke="#c9a9b4" stroke-width="{bw + 6}"/>
  <path d="{hat['brim']}" stroke="#f6e9ee" stroke-width="{bw}"/>
  <path d="{hat['brim']}" stroke="#ffffff" stroke-width="{bw * 0.55}" transform="translate(0 {-bw * 0.14})"/>
  <circle cx="{px}" cy="{py}" r="{r + 3}" fill="#c9a9b4"/>
  <circle cx="{px}" cy="{py}" r="{r}" fill="#f6e9ee"/>
  <circle cx="{px - r * 0.18}" cy="{py - r * 0.2}" r="{r * 0.62}" fill="#ffffff"/>
</g>
</g>
</svg>'''

def edge_fade(w, h):
    """The page's radial-gradient(closest-side, #000 72%, transparent 100%) as an alpha channel."""
    n = 400
    m = Image.new('L', (n, n))
    m.putdata([round(255 * min(1, max(0, (1 - math.hypot((x + .5) / n * 2 - 1, (y + .5) / n * 2 - 1)) / 0.28)))
               for y in range(n) for x in range(n)])
    return m.resize((w, h), Image.LANCZOS)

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
        (tmp / f'{name}.svg').write_text(svg(w, h, hat))
        subprocess.run([CHROME, '--headless=new', f'--user-data-dir={tmp}/chrome', '--hide-scrollbars',
                        '--default-background-color=00000000', f'--window-size={w},{h + pad}',
                        f'--screenshot={tmp}/{name}.png', (tmp / f'{name}.svg').as_uri()],
                       check=True, capture_output=True, timeout=60)
        girl.alpha_composite(Image.open(tmp / f'{name}.png').convert('RGBA').crop((0, 0, w, h + pad)))
        girl.save(f'xmas/{name}.png', optimize=True)
        print('wrote', f'xmas/{name}.png', girl.size)
