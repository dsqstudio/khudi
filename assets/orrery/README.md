# Khudi’s orrery

The cat stays on the dune. The sky turns. At the centre of the instrument, the one thing that never moves is your folder.

[Watch the portrait film](khudi.mp4) · [Portrait GIF](khudi.gif) · [Cover](khudi.png) · [Wide GIF](../portable.gif) · [Alt text](alt.txt)

The [renderer](../../scripts/portable_demo.py) draws the brass, orbits, letters and glints of moonlight over the [original painting](../khudi-hero-clean.png). Both cuts follow the same eight bars at 75 beats a minute. The gold word turns just before the downbeat. Three stars meet above the dial once every 25.6 seconds.

## Render from the repository root

Use Python 3 with Pycairo, FFmpeg with libx264, and the Source Serif 4, Inter and JetBrains Mono fonts. Check that Source Serif 4 has its italic face. These tools are only needed to draw the film.

```sh
python3 scripts/portable_demo.py
python3 scripts/portable_demo.py --social
```

The first command writes the 720 × 400 loop to the README and book asset folders. The second draws the 1080 × 1350 silent film at 30 frames per second, a matching cover and the 540 × 675 loop here. Both GIFs repeat indefinitely at 10 frames per second. Their fine outer tick marks stay still to keep the files small.

To change the words, edit `SCORE` in the renderer. Keep a clear view of the moon and the dragon. Play the last line through to the first at phone width and check the longest word as it turns.
