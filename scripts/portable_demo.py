"""Khudi's case cards. Run with Pycairo, FFmpeg, Source Serif 4, Inter and JetBrains Mono.

python scripts/portable_demo.py           # looping README GIF
python scripts/portable_demo.py --social  # 4:5 film, GIF and still in dist/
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
# The tab flips on the cut. The new words stay put until the next turn.
RUST, INK, GREEN = "ad352a", "14243a", "11635e"
SCENES = [
    (0,    "I told Codex.", "Claude listened.", "CODEX", "b4c8e2"),
    (3.25,  "New app.", "Same taste.", "CLAUDE CODE", "ffbf9c"),
    (6.25,    "Memory works", "like case law.", "01   /   MEMORY", GOLD),
    (9.5,   "Skills travel", "in layers.", "02   /   TYPECRAFT LAYER", TEAL),
    (13,   "One tool.", "Two AI apps.", "03   /   MCP PROFILE", GOLD),
    (16,   "One command.", "Hooks & rules.", "$ khudi init", TEAL),
    (20, "Three machines.", "One setup.", "~/.khudi/", GOLD),
    (23,   "Switch models.", "Keep your setup.", "~/.khudi/", GOLD),
]
DURATION = 26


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
    x, y, w = (-100, 825, 1280) if portrait else (585, 314, 1255)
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
    end = 1490 if portrait else 1080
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


def tick(x, y, amount):
    if amount <= 0:
        return
    circle(x, y, 26*amount, GREEN)
    if amount > .65:
        line([(x-12, y), (x-3, y+9), (x+14, y-11)], PAPER, 1, 6)


def paper():
    for angle, col in [(-.063, "a67139"), (.044, "daae6c"), (0, PAPER)]:
        ctx.save()
        ctx.rotate(angle)
        rect(-454, -268, 908, 536, 25, col)
        ctx.restore()
    rect(-441, -255, 882, 510, 17, "c99e62", 2)
    for y in (-228, 228):
        for x in (-413, 413):
            star(x, y, 13, "bd9257")


def stroke(x, y, length, amount):
    if amount > 0:
        line([(x, y+7), (x+amount*length*.55, y-3), (x+amount*length, y-8)], RUST, .93, 13)
        glow(x+amount*length, y-8, 20, "e07d46", .6)


def label(s, x, y):
    text(s, x, y, 44, GREEN, MONO, bold=True, centre=False)


def rows(items, u):
    for j, (left, right) in enumerate(items):
        y = -61+j*117
        label(left, -380, y+15)
        amount = ease((u-.12-j*.38)/.24)
        if amount:
            ctx.save()
            ctx.translate(0, (1-amount)*22)
            ctx.push_group()
            text(right, -75, y+17, 51, INK, SANS, bold=True, centre=False)
            ctx.pop_group_to_source()
            ctx.paint_with_alpha(amount)
            ctx.restore()
        if j < len(items)-1:
            line([(-385, y+59), (385, y+59)], "c99e62", .74)


def example(i, u):
    if i == 0:
        text("We are thrilled", 0, -25, 88, INK, bold=True)
        text("to announce…", 0, 65, 88, INK, bold=True)
        stroke(-340, -53, 681, ease((u-.42)/.28))
        stroke(-331, 38, 645, ease((u-.69)/.24))
        a = ease((u-.94)/.24)
        if a:
            ctx.save()
            ctx.translate(0, 171)
            ctx.scale(a, a)
            ctx.rotate(-.042)
            rect(-400, -55, 800, 110, 8, INK)
            text("“Just say it plainly.”", 0, 25, 76, GOLD, italic=True, bold=True)
            ctx.restore()
    elif i == 1:
        text("Our bakery opens", 0, -20, 82, INK, bold=True)
        text("on 3 June at 7 in", 0, 74, 82, INK, bold=True)
        text("the morning.", 0, 168, 82, INK, bold=True)
        a = ease((u-.37)/.58)
        line([(-213, 96), (-213+373*a, 96)], GREEN, a, 7)
    elif i == 2:
        label("THE DRAFT", -380, -70)
        text("“We are thrilled…”", -380, 5, 68, INK, centre=False)
        line([(-380, 44), (380, 44)], "c99e62")
        amount = ease((u-.56)/.34)
        ctx.save()
        ctx.translate(0, 23*(1-amount))
        ctx.push_group()
        label("MY CORRECTION", -380, 115)
        text("“Just say it plainly.”", -380, 198, 76, INK, italic=True, bold=True, centre=False)
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(amount)
        ctx.restore()
    elif i == 3:
        rows([("Skill", "When to chart"), ("Tool", "Draw the chart")], u)
        rect(-384, 129, 768, 90, 12, INK)
        text("6 of 8 sold", -207, 191, 51, PAPER, SANS, bold=True)
        for j in range(8):
            x = -22+j*46
            rect(x, 150, 41, 50, 3, "50617a")
            if j < 6 and u > .95+j*.075:
                rect(x, 150, 41, 50, 3, GOLD)
    elif i == 4:
        text("My calendar", 0, -19, 84, INK, bold=True)
        line([(-382, 24), (382, 24)], "c99e62")
        for j, app in enumerate(["Codex", "Claude Code"]):
            y = 86 + j*92
            text(app, -370, y+18, 55, INK, SANS, bold=True, centre=False)
            circle(338, y, 26, GREEN, .8, 3)
            a = ease((u-.42-j*.53)/.19)
            tick(338, y, a)
            if a:
                text("Approved", 184, y+14, 44, GREEN, SANS, bold=True)
    elif i == 5:
        for j, (app, feature) in enumerate([("Claude Code", "Hooks"), ("Codex", "Review hooks"), ("Cursor", "Rules")]):
            y = -62+120*j
            text(app, -381, y+18, 53, INK, SANS, bold=True, centre=False)
            if j < 2:
                line([(-381, y+58), (381, y+58)], "c99e62")
            a = ease((u-.2-.43*j)/.25)
            if a:
                ctx.save()
                ctx.translate(0, 27*(1-a))
                text(feature, 200, y+16, 46, GREEN, MONO, bold=True)
                ctx.restore()
    elif i == 6:
        rows([("Laptop", "Codex"), ("Desktop", "Claude Code"), ("Agent", "Hermes")], u)
    else:
        text("Your memory,", 0, -23, 78, INK, bold=True)
        text("skills and tools.", 0, 77, 78, INK, bold=True)
        text("At home in any AI.", 0, 192, 76, GREEN, italic=True, bold=True)


def stage(t, portrait):
    # One document stays in place. Its heading and contents turn together.
    i = max(j for j, scene in enumerate(SCENES) if scene[0] <= t)
    start, first, last, banner, ink = SCENES[i]
    u = t-start
    end = SCENES[i+1][0] if i+1 < len(SCENES) else DURATION
    turn = ease(min(u, end-t)/.19)
    cx, cy = (540, 685) if portrait else (504, 494)
    ctx.save()
    ctx.translate(cx, cy)
    # Leave a clear band for the headline and the cat in the portrait cut.
    if portrait:
        ctx.scale(1.23, .79)
    else:
        ctx.scale(1.12, 1.12)
    dial(t, portrait)
    ctx.restore()
    ctx.save()
    ctx.translate(cx, cy)
    # The case stays in place as the new sheet lands on the stack.
    ctx.rotate(-.03*(1-turn))
    ctx.translate(0, -16*(1-turn))
    paper()
    ctx.save()
    ctx.translate(0, -191)
    ctx.scale(1, max(.016, turn))
    rect(-436, -63, 872, 125, 14, ink)
    text(banner, 0, 20, 57 if len(banner) > 18 else 66, INK, MONO, bold=True)
    ctx.restore()
    if turn > 0:
        ctx.push_group()
        example(i, u)
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(turn)
    ctx.restore()

    x = 540 if portrait else 1350
    y = 82 if portrait else 130
    text("khudi.", x, y, 65, GOLD, bold=True)
    for d in (-1, 1):
        star(x+151*d, y-19, 15)
        line([(x+d*185, y-19), (x+d*332, y-19)], GOLD, .7)
    ctx.save()
    ctx.translate(x, y+123+25*(1-turn))
    ctx.push_group()
    text(first, 0, 0, 108 if portrait else 94, PAPER, bold=True)
    text(last, 0, 118 if portrait else 105, 114 if portrait else 96, GOLD, italic=True, bold=True)
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(turn)
    ctx.restore()
    # A comet tracks the current beat. It crosses the last star on the loop.
    y = 1282 if portrait else 911
    for j in range(len(SCENES)):
        dx = x+71*(j-3.5)
        if j:
            line([(dx-56, y), (dx-14, y)], GOLD, .63, 2)
        star(dx, y, 11 if i != j else 18, PAPER if i == j else GOLD)
    dx = x+71*(i-3.5+(u/(end-start) if i+1 < len(SCENES) else 0))
    glow(dx, y, 50, GOLD, .86*turn)
    star(dx, y, 15, PAPER, turn)


def frame(t, portrait):
    global ctx
    # Start on a fully open sheet. The last turn finishes as the loop repeats.
    t = (t+.21) % DURATION
    img = cairo.ImageSurface(cairo.FORMAT_RGB24, *((1080, 1350) if portrait else (900, 500)))
    ctx = cairo.Context(img)
    if not portrait:
        ctx.scale(.5, .5)
    options = cairo.FontOptions()
    options.set_hint_metrics(cairo.HINT_METRICS_OFF)
    ctx.set_font_options(options)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    sky(portrait)
    stage(t, portrait)
    return img


def render(social):
    rate = 30 if social else 12
    target = ROOT / ("dist/khudi.mp4" if social else "assets/portable.gif")
    target.parent.mkdir(exist_ok=True)
    if social:
        frame(1.5, True).write_to_png(str(target.with_suffix(".png")))
    palette = ("split[a][b];[a]palettegen[p];"
               "[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle")
    codec = (["-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart"] if social else
             ["-filter_complex", palette, "-loop", "0"])
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pixel_format", "bgr0",
           "-video_size", "1080x1350" if social else "900x500", "-framerate", str(rate),
           "-i", "-", *codec, str(target)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for i in range(rate * DURATION):
            encoder.stdin.write(frame(i/rate, social).get_data())
    if encoder.returncode:
        raise subprocess.CalledProcessError(encoder.returncode, cmd)
    if social:
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(target),
                        "-filter_complex", "fps=12,scale=648:810:flags=lanczos," + palette,
                        "-loop", "0", str(target.with_suffix(".gif"))], check=True)
    else:
        (ROOT / "docs/assets/portable.gif").write_bytes(target.read_bytes())


if __name__ == "__main__":
    render("--social" in sys.argv)
