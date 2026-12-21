"""Khudi's orrery. See assets/orrery/README.md for the two cuts."""
import argparse
import random
import subprocess
from math import cos, pi, sin, tau
from pathlib import Path

import cairo

ROOT = Path(__file__).resolve().parents[1]
ART = cairo.ImageSurface.create_from_png(str(ROOT / "assets/khudi-hero-clean.png"))
GOLD, PAPER, TEAL, NIGHT = "f6cf8a", "fff5e0", "95e0da", "091526"
SERIF, SANS, MONO = "Source Serif 4", "Inter", "JetBrains Mono"

# Eight bars at 75 bpm. The new line lands on beat one and holds for three beats.
BEAT = 60 / 75
BAR = 4 * BEAT
MODELS = ("Claude", "GPT", "Gemini")
APPS = ("Claude Code", "Codex", "Cursor")
MACHINES = ("Laptop", "Desktop", "Agent")
HOME = ("Memory", "Skills", "Tools")
SCORE = [
    ("Change your", "model.", "Keep what you taught the last one.", MODELS),
    ("Change your", "app.", "Ask for a second opinion.", APPS),
    ("Change your", "computer.", "Take your files with you.", MACHINES),
    ("Memory as", "case law.", "What it did. What you said about it.", HOME),
    ("Share your", "skills.", "Layers bundle skills with their tools.", HOME),
    ("Choose your", "tools.", "Approve your MCP profile on each machine.", HOME),
    ("Run", "khudi init", "Khudi adds hooks or rules where supported.", APPS),
    ("At home in", "any AI.", "Your memory, skills and tools.", HOME),
]
DURATION = len(SCORE) * BAR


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


def text(s, x, y, size, col=PAPER, font=SERIF, italic=False, bold=False, alpha=1):
    ctx.select_font_face(font, int(italic), int(bold))
    ctx.set_font_size(size)
    box = ctx.text_extents(s)
    ctx.move_to(x - box.x_bearing - box.width/2, y)
    colour(col, alpha)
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


def polar(r, a):
    return r*cos(a), r*sin(a)


def sky(portrait, phase):
    # Leave the moon, dragon and cat in the original painting in one piece.
    colour(NIGHT)
    ctx.paint()
    x, y, w = (0, 874, 1080) if portrait else (585, 324, 1255)
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(w / ART.get_width(), w / ART.get_width())
    ctx.set_source_surface(ART)
    ctx.paint()
    for dx, dy in [(0, 160), (386, 0)]:
        fade = cairo.LinearGradient(0, 0, dx, dy)
        fade.add_color_stop_rgba(0, *rgb(NIGHT), 1)
        fade.add_color_stop_rgba(1, *rgb(NIGHT), 0)
        ctx.set_source(fade)
        ctx.paint()
    ctx.restore()
    end = 1350 if portrait else 1000
    shade = cairo.LinearGradient(0, end-225, 0, end)
    shade.add_color_stop_rgba(0, *rgb(NIGHT), 0)
    shade.add_color_stop_rgba(.7, *rgb(NIGHT), .87)
    shade.add_color_stop_rgba(1, *rgb(NIGHT), 1)
    ctx.set_source(shade)
    ctx.paint()
    rng = random.Random(231)
    for _ in range(510):
        x, y = rng.uniform(0, 1080 if portrait else 1800), rng.uniform(0, 1000)
        if y < (875 if portrait else 345) or (x < 844 and not portrait):
            circle(x, y, rng.uniform(.5, 2), PAPER, rng.uniform(.15, .65))

    # A few glints across the moon's reflection, well below the turning dial.
    mx, my = (391, 1138) if portrait else (1040, 630)
    for j in range(32):
        dx, dy = rng.gauss(0, 31), rng.uniform(0, 87)
        a = (.5+.5*cos((j%5+2)*phase + j*37))**6
        w = rng.uniform(5, 18)
        line([(mx+dx-w*a, my+dy), (mx+dx+w*a, my+dy)], PAPER, .48*a, 1.5)


def dial(phase, film):
    glow(0, 0, 566, "427f9e", .84)
    for r, a in [(424, .27), (399, .85), (393, .42), (358, .7), (351, .32), (287, .53)]:
        circle(0, 0, r, GOLD, a, 1.6)
    ctx.save()
    if film:  # Keep the fine engraved ticks still in the smaller GIFs.
        ctx.rotate(phase/6)
    for i in range(180):
        length = 31 if i%15 == 0 else 19 if i%5 == 0 else 8
        line([(0, 390-length), (0, 390)], GOLD, .88 if i%5 == 0 else .54, 2)
        if i%15 == 0:
            line([(-14, 399), (0, 425), (14, 399)], GOLD, .7)
            star(0, 424, 18, GOLD)
        elif i%5 == 0:
            circle(0, 412, 2.7, GOLD, .87)
        ctx.rotate(tau/180)
    ctx.restore()

    # Two counter-rotating sets of ellipses open and close like a rose.
    # Six axes repeat every 30 degrees. Each family advances by whole petals.
    for direction, ink in [(1, GOLD), (-1, TEAL)]:
        for i in range(6):
            ctx.save()
            ctx.rotate(i*pi/6 + direction*phase/4)
            ctx.scale(1, .52 + .09*cos(phase*2))
            circle(0, 0, 354, ink, .5, 2)
            ctx.restore()
    # Three wandering stars. Once per orbit all three cross the zenith together.
    for speed, radius, ink in [(1, 424, GOLD), (-2, 398, TEAL), (3, 357, GOLD)]:
        a = speed*(phase+pi/8) - pi/2
        step = .019 if speed > 0 else -.019
        for j in range(33):
            angles = sorted((a-(j+1)*step, a-j*step))
            ctx.arc(0, 0, radius, *angles)
            colour(ink, (1-j/33)**2)
            ctx.set_line_width(4)
            ctx.stroke()
        x, y = polar(radius, a)
        glow(x, y, 90, ink, .88)
        star(x, y, 21, PAPER)


def hub():
    # This stays put. Everything the viewer can change turns around it.
    glow(0, 0, 218, GOLD, .65)
    for i in range(96):
        a = tau*i/96
        length = 30 if i%4 == 0 else 17 if i%2 == 0 else 8
        line([polar(153, a), polar(153+length, a)], GOLD, .85, 1.8)
    circle(0, 0, 152, NIGHT)
    circle(0, 0, 152, GOLD, 1, 3)
    circle(0, 0, 143, GOLD, .56, 1.5)
    glow(0, -4, 147, "b77e40", .46)
    rect(-99, -82, 77, 46, 10, "bf8749")
    rect(-99, -65, 198, 123, 10, "bf8749")
    for i, col in enumerate((TEAL, PAPER)):
        rect(-91, -58+i*11, 182, 98, 6, col)
    rect(-106, -34, 212, 96, 10, GOLD)
    shine = cairo.LinearGradient(-87, -44, -30, 73)
    shine.add_color_stop_rgba(0, 1, 1, .92, .75)
    shine.add_color_stop_rgba(1, 1, .78, .42, 0)
    ctx.rectangle(-100, -29, 200, 85)
    ctx.set_source(shine)
    ctx.fill()
    rect(-100, -28, 200, 84, 7, "aa773e", 2)
    text("~/.khudi/", 0, 24, 34, NIGHT, MONO, bold=True)
    for d in (-1, 1):
        line([(d*17, 91), (d*74, 91)], GOLD, .8)
    star(0, 91, 13)


def symbol(group, n, ink):
    if group == HOME:
        if n == 0:  # An open book
            for d in (-1, 1):
                ctx.move_to(0, -18)
                ctx.rel_curve_to(12*d, -9, 25*d, -12, 39*d, -8)
                ctx.rel_line_to(0, 50)
                ctx.rel_curve_to(-14*d, -5, -27*d, -1, -39*d, 8)
                ctx.close_path()
                colour(ink)
                ctx.set_line_width(4)
                ctx.stroke()
            star(0, -37, 10, ink)
        elif n == 1:  # Sheets
            line([(0, -36), (43, -15), (0, 6), (-43, -15), (0, -36)], ink, 1, 4)
            for y in (0, 15):
                line([(-43, y), (0, y+21), (43, y)], ink, 1, 4)
        else:  # A key
            ctx.rotate(-pi/4)
            circle(25, 0, 18, ink, 1, 5)
            line([(7, 0), (-43, 0), (-43, 16)], ink, 1, 6)
            line([(-28, 0), (-28, 12)], ink, 1, 6)
    elif group == MODELS:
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
    elif group == APPS:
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


def satellites(phase, i, turn):
    group = SCORE[i][3]
    for n, name in enumerate(group):
        active = 3 <= i <= 5 and i-3 == n
        a = -pi/2 + tau*n/3 + phase - .085*sin(8*phase)
        ink = GOLD if active else TEAL
        line([polar(150, a), polar(290, a)], ink, .85, 3)
        x, y = polar(176, a)
        star(x, y, 9, PAPER)
        ctx.save()
        ctx.translate(*polar(287, a))
        if active:
            glow(0, 0, 174, GOLD, .98)
            circle(0, 0, 109, GOLD, .7, 1.5)
        circle(0, 0, 101, NIGHT)
        glow(0, -25, 101, "c9913d" if active else "2f778c", .53)
        circle(0, 0, 101, ink, .98, 4 if active else 2)
        circle(0, 0, 94, ink, .59, 1.5)
        ctx.save()
        ctx.scale(turn, turn)
        ctx.translate(0, -35 if name == "Claude Code" else -18)
        symbol(group, n, ink)
        ctx.restore()
        if turn > .1:
            ctx.save()
            ctx.scale(1, turn)
            if name == "Claude Code":
                text("Claude", 0, 31, 31, PAPER, SANS, bold=True)
                text("Code", 0, 64, 31, PAPER, SANS, bold=True)
            else:
                text(name, 0, 57, 34, PAPER, SANS, bold=True)
            ctx.restore()
        ctx.restore()


def lettering(portrait, i, progress):
    x = 540 if portrait else 1307
    y = 73 if portrait else 98
    text("khudi.", x, y, 60, GOLD, bold=True)
    for d in (-1, 1):
        star(x+137*d, y-18, 12)
        line([(x+165*d, y-18), (x+293*d, y-18)], GOLD, .72)

    # Let the eye keep "Change your" while the gold word turns.
    current, following = SCORE[i], SCORE[(i+1) % len(SCORE)]
    fixed = current[0] == following[0]
    positions = []
    for title, word, _, _ in (current, following):
        if portrait:
            ctx.set_font_size(89)
            ctx.select_font_face(SERIF, 0, 1)
            left = ctx.text_extents(title).width
            ctx.select_font_face(SERIF, 1, 0)
            right = ctx.text_extents(word).width
            positions.append((x-(right+24)/2, x+(left+24)/2))
        else:
            positions.append((x, x))

    def roll(s, cx, base, size, ink, offset, italic=False):
        if abs(offset) >= 1:
            return
        ctx.save()
        ctx.rectangle(0, base-size*.77, 1800, size*1.04)
        ctx.clip()
        text(s, cx, base+offset*size, size, ink, italic=italic, bold=not italic,
             alpha=1-ease(abs(offset)*1.73))
        ctx.restore()

    for j, (title, word, caption, _) in enumerate((current, following)):
        tx, wx = positions[j]
        if fixed:
            # Track both words with the end of the shared title as it recentres.
            shift = (progress-j)*(positions[1][0]-positions[0][0])
            tx += shift
            wx += shift
        if not (fixed and j):
            roll(title, tx, 177 if portrait else 212, 89 if portrait else 105,
                 PAPER, 0 if fixed else j-progress)
        roll(word, wx, 177 if portrait else 340, 89 if portrait else 122, GOLD, j-progress, True)
        roll(caption, x, 1294 if portrait else 912, 46 if portrait else 39, PAPER, j-progress, True)


def frame(t, size):
    global ctx
    w, h = size
    portrait = w < h
    film = size == FILM
    img = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
    ctx = cairo.Context(img)
    scale = w / (1080 if portrait else 1800)
    ctx.scale(scale, scale)
    options = cairo.FontOptions()
    options.set_hint_metrics(cairo.HINT_METRICS_OFF)
    ctx.set_font_options(options)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    # Put the seam in a reading hold, half a beat after the word settles.
    t = (t + BEAT/2) % DURATION
    phase = tau*t/DURATION
    i = int(t/BAR)
    # Begin the half-second change before the next downbeat.
    roll = ease(1 - ((i + 1) * BAR - t) / .5)
    sky(portrait, phase)
    ctx.save()
    ctx.translate(*((540, 575) if portrait else (481, 502)))
    if portrait:
        ctx.scale(.80, .80)
    dial(phase, film)
    same_group = SCORE[i][3] == SCORE[(i + 1) % len(SCORE)][3]
    turn = 1 if same_group else max(.001, abs(1 - 2*roll))
    satellites(phase, (i + round(roll)) % len(SCORE), turn)
    hub()
    ctx.restore()
    lettering(portrait, i, roll)
    return img


# Render both GIFs directly. Re-encoding the compressed film makes the
# still sky change slightly on every frame and greatly increases GIF size.
FILM = (1080, 1350)
OUT = ROOT / "assets/orrery"
PALETTE = ("split[a][b];[a]palettegen=max_colors=216[p];"
           "[b][p]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle")


def render(target, size):
    video = target.suffix == ".mp4"
    fps = 30 if video else 10
    codec = (["-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
             if video else ["-filter_complex", PALETTE, "-loop", "0"])
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pixel_format", "bgr0",
           "-video_size", f"{size[0]}x{size[1]}", "-framerate", str(fps), "-i", "-", *codec, str(target)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for n in range(round(fps * DURATION)):
            encoder.stdin.write(frame(n/fps, size).get_data())
    if encoder.returncode:
        raise subprocess.CalledProcessError(encoder.returncode, cmd)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--social", action="store_true", help="Render the portrait film, GIF and cover.")
    if parser.parse_args().social:
        OUT.mkdir(exist_ok=True)
        render(OUT / "khudi.gif", (540, 675))
        render(OUT / "khudi.mp4", FILM)
        frame(BEAT, FILM).write_to_png(str(OUT / "khudi.png"))
    else:
        wide = ROOT / "assets/portable.gif"
        render(wide, (720, 400))
        (ROOT / "docs/assets/portable.gif").write_bytes(wide.read_bytes())
