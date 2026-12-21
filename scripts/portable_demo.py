"""Render the README loop with rsvg-convert and FFmpeg."""
from math import cos, pi
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FPS, DURATION = 12, 9
background = (ROOT / "assets/diagrams/tool-profiles.svg").read_text().split('  <text x="40"')[0]
machines = [
    ("Laptop", "Codex  ·  Cursor", "M-141 97H141L133 105H-133Z"),
    ("Desktop", "Claude Code  ·  Antigravity", "M-14 95H14L17 111H43V115H-43V111H-17Z"),
    ("Personal agent", "Hermes  ·  OpenClaw", "M-104 96H-80V103H-104ZM80 96H104V103H80Z"),
]


def frame(t):
    def ease(a):
        return (1-cos(pi*min(1,max(0,(t-a)/.65))))/2

    svg = background + """
    <text x="40" y="56" class="title">Three computers. One .khudi folder of your own.</text>
    <text x="40" y="86">Keep your words in sync. Choose the apps and tools on each machine.</text>
    <text x="480" y="143" class="mono mid">Syncthing · brain/</text>
    <path d="M164 168H796" stroke="#8CCFC9" stroke-dasharray="3 5" fill="none"/>
    <path d="M0 364Q170 303 488 355T960 329V470H0Z" fill="#52453F"/>
    <path d="M0 390Q245 356 464 393T960 375V470H0Z" fill="url(#sand)"/>"""
    for i, (label, apps, stand) in enumerate(machines):
        x = 164 + 316*i
        alpha = ease(.3+2*i)*(1-ease(8.3))
        svg += f"""
        <g transform="translate({x},238)">
          <text y="-28" class="name mid">{label}</text>
          <path d="{stand}" fill="#CBD4DF"/>
          <rect x="-129" y="-7" width="258" height="103" rx="9" fill="#0B1320" stroke="#CBD4DF" stroke-width="2"/>
          <text class="mid mono" y="20">{apps}</text>
          <path d="M-111 32H111" stroke="#354758"/>
          <circle cy="-70" r="6" fill="#132035" stroke="#8CCFC9"/>
          <g opacity="{alpha}">
            <circle cy="-70" r="6" fill="#8CCFC9"/>
            <text class="mid" y="56">“Use the full title</text>
            <text class="mid" y="77">of each paper.”</text>
          </g>
        </g>"""
    x = 164 + 632*min(1,max(0,(t-.65)/4))
    caption = ("Save a correction on your laptop." if t < 2.3 else
               "Syncthing carries the words to the other two." if t < 5 else
               "Your log travels. Your sign-ins stay local.")
    return svg + f"""
    <g opacity="{ease(.2)*(1-ease(4.5))}">
      <circle cx="{x}" cy="168" r="22" fill="url(#glow)"/>
      <circle cx="{x}" cy="168" r="6" fill="#F7D595"/>
    </g>
    <text x="480" y="442" class="ink mid" style="font-size:20px">{caption}</text>
    </g></svg>"""


if __name__ == "__main__":
    out = ROOT / "assets/portable.gif"
    with tempfile.TemporaryDirectory() as folder:
        for i in range(FPS*DURATION):
            subprocess.run(["rsvg-convert", "-o", f"{folder}/{i:03d}.png"],
                           input=frame(i/FPS).encode(), check=True)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS),
                        "-i", f"{folder}/%03d.png", "-filter_complex",
                        "format=rgb24,split[a][b];[a]palettegen[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle",
                        "-loop", "0", str(out)], check=True)
    (ROOT / "docs/assets/portable.gif").write_bytes(out.read_bytes())
