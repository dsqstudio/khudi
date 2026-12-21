"""Khudi's orrery. Run with Pycairo, FFmpeg, Source Serif 4, Inter and JetBrains Mono.

python scripts/portable_demo.py           # looping README GIF
python scripts/portable_demo.py --social  # 4:5 film and still in dist/
"""
import random
import subprocess
import sys
from math import cos, pi, sin, tau
from pathlib import Path

import cairo

ROOT = Path(__file__).resolve().parents[1]
ART = cairo.ImageSurface.create_from_png(str(ROOT / "assets/khudi-hero-clean.png"))
GOLD, PAPER, TEAL, NIGHT = "f6cf8a", "fff5e0", "95e0da", "091526"
SERIF, SANS, MONO = "Source Serif 4", "Inter", "JetBrains Mono"
DURATION = 20
SCENES = [
    ("Change your", "model.", ("Claude", "GPT", "Gemini")),
    ("Change your", "app.", ("Codex", "Cursor", "Claude Code")),
    ("Change your", "computer.", ("Laptop", "Desktop", "Personal agent")),
    ("Keep your", "setup.", ()),
    ("At home in", "any AI.", ()),
]


def ease(v):
    return (1 - cos(pi * max(0, min(1, v)))) / 2


def rgb(col):
    return tuple(b / 255 for b in bytes.fromhex(col))


def colour(col, alpha=1):
    ctx.set_source_rgba(*rgb(col), alpha)


def circle(x, y, r, col, a=1, stroke=0):
    ctx.new_path()
    ctx.arc(x, y, r, 0, tau)
    colour(col, a)
    if stroke:
        ctx.set_line_width(stroke)
        ctx.stroke()
    else:
        ctx.fill()


def glow(x, y, r, col, alpha):
    light = cairo.RadialGradient(x, y, 0, x, y, r)
    for pos, strength in [(0, 1), (.23, .48), (.6, .11), (1, 0)]:
        light.add_color_stop_rgba(pos, *rgb(col), alpha * strength)
    ctx.set_source(light)
    ctx.rectangle(x-r, y-r, r*2, r*2)
    ctx.fill()


def line(points, col, a=1, width=2):
    ctx.new_path()
    for p in points:
        ctx.line_to(*p)
    colour(col, a)
    ctx.set_line_width(width)
    ctx.stroke()


def star(x, y, r, col=GOLD, a=1):
    for i in range(8):
        d = r if i % 2 == 0 else r*.23
        ctx.line_to(x + cos(i*pi/4)*d*.79, y + sin(i*pi/4)*d)
    colour(col, a)
    ctx.fill()


def text(s, x, y, size, col=PAPER, font=SERIF, italic=False, bold=False, centre=True):
    ctx.select_font_face(font, int(italic), int(bold))
    ctx.set_font_size(size)
    box = ctx.text_extents(s)
    ctx.move_to(x - (box.x_bearing+box.width/2 if centre else 0), y)
    colour(col)
    ctx.show_text(s)
    ctx.new_path()


def rect(x, y, w, h, r, col, stroke=0):
    for i, (u, v) in enumerate([(x+w-r, y+r), (x+w-r, y+h-r), (x+r, y+h-r), (x+r, y+r)]):
        ctx.arc(u, v, r, (i-1)*pi/2, i*pi/2)
    ctx.close_path()
    colour(col)
    if stroke:
        ctx.set_line_width(stroke)
        ctx.stroke()
    else:
        ctx.fill()


def sky(portrait):
    # The unlettered painting sits beneath the brass dial, at its native aspect.
    colour(NIGHT)
    ctx.paint()
    x, y, w = (-100, 760, 1280) if portrait else (585, 314, 1255)
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(w / ART.get_width(), w / ART.get_width())
    ctx.set_source_surface(ART)
    ctx.paint()
    for dx, dy in [(0, 177), (386, 0)]:
        fade = cairo.LinearGradient(0, 0, dx, dy)
        fade.add_color_stop_rgba(0, *rgb(NIGHT), 1)
        fade.add_color_stop_rgba(1, *rgb(NIGHT), 0)
        ctx.set_source(fade)
        ctx.paint()
    ctx.restore()
    end = 1350 if portrait else 1000
    shade = cairo.LinearGradient(0, end-288, 0, end)
    shade.add_color_stop_rgba(0, *rgb(NIGHT), 0)
    shade.add_color_stop_rgba(.6, *rgb(NIGHT), .87)
    shade.add_color_stop_rgba(1, *rgb(NIGHT), 1)
    ctx.set_source(shade)
    ctx.paint()
    rng = random.Random(231)
    for i in range(400):
        x, y = rng.uniform(0, 1080 if portrait else 1800), rng.uniform(0, 1000)
        if y < 800 or (x < 844 and not portrait):
            circle(x, y, rng.uniform(.5, 2), PAPER, rng.uniform(.15, .65))


def dial(t, portrait):
    phase = tau*t/DURATION
    glow(0, 0, 511, "488fa9", .49)
    for r, a in [(418, .27), (398, .64), (393, .35), (355, .6), (311, .35), (212, .5), (202, .3)]:
        circle(0, 0, r, GOLD, a, 1.5)
    ctx.save()
    if portrait:
        ctx.rotate(phase/6)
    for i in range(180):
        length = 32 if i%15 == 0 else 20 if i%5 == 0 else 9
        line([(0, 391-length), (0, 391)], GOLD, .87 if i%5 == 0 else .46, 2)
        if i%15 == 0:
            star(0, 418, 11)
        ctx.rotate(tau/180)
    ctx.restore()
    for i in range(6):
        ctx.save()
        ctx.rotate(i*tau/12 - (phase/6 if portrait else 0))
        ctx.scale(1, .48)
        circle(0, 0, 355, TEAL, .27, 2)
        ctx.restore()
    for i in range(3):
        angle = phase*(i+1) + i*2
        r = [398, 212, 355][i]
        col = TEAL if i == 1 else GOLD
        for j in range(26):
            ctx.arc(0, 0, r, angle-(j+1)*.02, angle-j*.02)
            colour(col, (1-j/26)*.9)
            ctx.set_line_width(3)
            ctx.stroke()
        x, y = r*cos(angle), r*sin(angle)
        glow(x, y, 55, col, .86)
        star(x, y, 16, PAPER)


def folder(opened):
    ctx.save()
    ctx.translate(0, -8-256*opened)
    ctx.scale(1-.17*opened, 1-.17*opened)
    glow(0, 0, 230, GOLD, .46)
    circle(0, 0, 158, NIGHT, .94)
    circle(0, 0, 158, GOLD, .95, 2)
    circle(0, 0, 148, GOLD, .4, 1)
    rect(-108, -91, 83, 52, 11, "cd9045")
    rect(-108, -74, 216, 128, 11, "cd9045")
    for i, col in enumerate((TEAL, PAPER, "ddac62")):
        rect(-99, -66+i*12-i*10*opened, 198, 106, 6, col)
    rect(-115, -41, 230, 104, 11, GOLD)
    shine = cairo.LinearGradient(-105, -45, -54, 55)
    shine.add_color_stop_rgba(0, 1, 1, .92, .58)
    shine.add_color_stop_rgba(1, 1, 1, .92, 0)
    ctx.rectangle(-109, -35, 218, 92)
    ctx.set_source(shine)
    ctx.fill()
    rect(-110, -36, 220, 94, 8, "ad773e", 2)
    text("~/.khudi/", 0, 22, 36, NIGHT, MONO, bold=True)
    line([(-89, 96), (-18, 96)], GOLD, .75)
    line([(89, 96), (18, 96)], GOLD, .75)
    star(0, 96, 17)
    ctx.restore()


def symbol(kind, n):
    if kind == 0:
        # Three little planets, each with its own light and terminator.
        col = ["f3a480", "96e6cb", "aec6ff"][n]
        glow(0, 0, 90, col, .42)
        planet = cairo.RadialGradient(-14, -16, 2, 2, 3, 40)
        for pos, ink in [(0, PAPER), (.44, col), (1, "24364d")]:
            planet.add_color_stop_rgb(pos, *rgb(ink))
        ctx.set_source(planet)
        ctx.arc(0, 0, 36, 0, tau)
        ctx.fill()
        circle(0, 0, 36, col, .87, 1.5)
        ctx.rotate([-.44, .6, -.8][n])
        ctx.scale(1, .23)
        circle(0, 0, 58, col, .79, 4)
    elif kind == 1:
        rect(-42, -34, 84, 68, 7, PAPER, 3)
        line([(-42, -17), (42, -17)], PAPER)
        for j in range(3):
            circle(-32+j*9, -25, 2.5, GOLD)
        text([">_", "{ }", "/"][n], 0, 19, 30, TEAL, MONO, bold=True)
    elif n == 2:
        for i in [-1, 0, 1]:
            rect(-37, i*26-10, 74, 20, 5, PAPER, 3)
            circle(24, i*26, 4, TEAL)
            line([(-26, i*26), (-9, i*26)], GOLD)
    else:
        rect(-43, -34, 86, 57, 5, PAPER, 3)
        if n == 0:
            line([(-52, 31), (52, 31)], PAPER, 1, 6)
        else:
            line([(0, 23), (0, 36)], PAPER, 1, 6)
            line([(-22, 36), (22, 36)], PAPER, 1, 4)
        star(0, -5, 17, TEAL)


def satellites(scene, u):
    for i, label in enumerate(SCENES[scene][2]):
        angle = -pi/2 + tau/3*(i + ease((u-.6)/1.14) + ease((u-2.21)/1.14))
        ctx.save()
        # A point of light runs out along each spoke, back to the same hub.
        ctx.rotate(angle)
        line([(156, 0), (212, 0)], TEAL, .85, 3)
        glow(157, 0, 55, GOLD, .63)
        star(157, 0, 11)
        glow(185-25*cos(u*pi*2), 0, 16, TEAL, .97)
        circle(185-25*cos(u*pi*2), 0, 3.5, PAPER)
        ctx.translate(290, 0)
        ctx.rotate(-angle)
        glow(0, 0, 147, TEAL, .55)
        circle(0, 0, 92, NIGHT)
        circle(0, 0, 92, TEAL, .86, 2)
        circle(0, 0, 85, TEAL, .37, 1)
        ctx.translate(0, -19)
        ctx.save()
        symbol(scene, i)
        ctx.restore()
        size = 32 if len(label) < 8 else 27
        width = max(155, len(label)*size*.59+30)
        rect(-width/2, 47, width, 51, 14, "132b40")
        rect(-width/2, 47, width, 51, 14, "548185", 2)
        text(label, 0, 83, size, PAPER, SANS, bold=True)
        ctx.restore()


def contents(u):
    for i, (name, path) in enumerate([("Memory", "profiles/default/brain/"),
                                      ("Layers", "khudi.toml + khudi.lock"),
                                      ("MCP tools", "mcp.toml")]):
        amount = ease((u+.2-i*.37)/.45)
        ctx.save()
        ctx.translate(0, -186+(113+i*127)*amount)
        ctx.push_group()
        rect(-392, -54, 784, 108, 16, "102338")
        rect(-392, -54, 784, 108, 16, GOLD, 2)
        star(-351, 0, 14, TEAL)
        text(name, -316, 13, 42, PAPER, centre=False)
        text(path, 113, 11, 33, GOLD, MONO)
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(amount)
        ctx.restore()


def frame(t, portrait):
    global ctx
    img = cairo.ImageSurface(cairo.FORMAT_RGB24, *((1080, 1350) if portrait else (900, 500)))
    ctx = cairo.Context(img)
    if not portrait:
        ctx.scale(.5, .5)
    options = cairo.FontOptions()
    options.set_hint_metrics(cairo.HINT_METRICS_OFF)
    ctx.set_font_options(options)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    sky(portrait)
    cx, cy = (540, 630) if portrait else (481, 502)
    ctx.save()
    ctx.translate(cx, cy)
    if portrait:
        ctx.scale(.91, .91)
    dial(t, portrait)
    opened = ease((t-11.56)/.69)*(1-ease((t-16.13)/.66))
    ctx.restore()
    captions = [
        '“Always tell me who funded the study.”',
        'My Research layer follows the citations.',
        'I connect my library on the machines I trust.',
        'The files are mine. I can take them with me.',
        'Your memory, skills and tools.',
    ]
    for i, (title, word, _) in enumerate(SCENES):
        start, end = [0, 4, 8, 12, 16.6, 20][i:i+2]
        u = t-start
        if i == 0 and t > 19:
            u = t-DURATION
        alpha = ease((u+.6)/.6)*(1-ease((u-(end-start)+.6)/.6))
        if alpha <= 0:
            continue
        ctx.save()
        ctx.push_group()
        if portrait:
            first = title+" "
            ctx.select_font_face(SERIF, 0, 1)
            ctx.set_font_size(85)
            split = ctx.text_extents(first).x_advance
            ctx.select_font_face(SERIF, 1, 0)
            x = 540 - (split + ctx.text_extents(word).x_advance)/2
            text(first, x, 171, 85, PAPER, bold=True, centre=False)
            text(word, x+split, 171+28*(1-alpha), 85, GOLD, italic=True, centre=False)
        else:
            text(title, 1307, 222+25*(1-alpha), 110, bold=True)
            text(word, 1307, 337+25*(1-alpha), 119, GOLD, italic=True)
        text(captions[i], 540 if portrait else 1307, 1216 if portrait else 876,
             43 if portrait else 39, PAPER, italic=True)
        ctx.translate(cx, cy)
        k = (.91 if portrait else 1)*(.69+.31*alpha)
        ctx.scale(k, k)
        if i < 3:
            satellites(i, u)
        elif i == 3:
            contents(u)
        else:
            for j, name in enumerate(["Memory", "Skills", "Tools"]):
                angle = -pi/2+j*tau/3
                x, y = 285*cos(angle), 285*sin(angle)
                rect(x-108, y-38, 216, 76, 37, NIGHT)
                rect(x-108, y-38, 216, 76, 37, GOLD, 2)
                text(name, x, y+14, 46, PAPER)
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(alpha)
        ctx.restore()
    ctx.save()
    ctx.translate(cx, cy)
    if portrait:
        ctx.scale(.91, .91)
    folder(opened)
    ctx.restore()
    x = 540 if portrait else 1307
    text("khudi.", x, 75 if portrait else 99, 57, GOLD, bold=True)
    for d in (-1, 1):
        star(x+125*d, 57 if portrait else 80, 10)
    text("github.com/dsqstudio/khudi", x, 1290 if portrait else 945, 32, GOLD, MONO)
    return img


def render(social):
    rate = 30 if social else 12
    target = ROOT / ("dist/khudi.mp4" if social else "assets/portable.gif")
    target.parent.mkdir(exist_ok=True)
    if social:
        frame(.5, True).write_to_png(str(target.with_suffix(".png")))
    codec = (["-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart"] if social else
             ["-filter_complex", "split[a][b];[a]palettegen[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle",
              "-loop", "0"])
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pixel_format", "bgr0",
           "-video_size", "1080x1350" if social else "900x500", "-framerate", str(rate),
           "-i", "-", *codec, str(target)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for i in range(rate * DURATION):
            encoder.stdin.write(frame(i/rate, social).get_data())
    if encoder.returncode:
        raise subprocess.CalledProcessError(encoder.returncode, cmd)
    if not social:
        (ROOT / "docs/assets/portable.gif").write_bytes(target.read_bytes())


if __name__ == "__main__":
    render("--social" in sys.argv)
