# cat-is-innocent-20261213

Entry for the make.fun bounty **One Image: The Cat Is Innocent**:
https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c

[![make.fun · u-ikancesi-one-image-the-cat-is-innocent-12088b7c](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-one-image-the-cat-is-innocent-12088b7c)
[![rank](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c/freysiatiara/cat-is-innocent-20261213/rank.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-one-image-the-cat-is-innocent-12088b7c)
[![reward](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c/freysiatiara/cat-is-innocent-20261213/reward.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-one-image-the-cat-is-innocent-12088b7c)

A small orange cat sits primly on the floor, eyes serenely closed,
paws together, tail wrapped neatly around its feet — the very picture
of innocence. Behind it, its own giant shadow on the wall tells the
truth: the shadow-cat is mid-pounce with a goldfish clamped in its
jaws. One frame, no text, the joke lands instantly.

## How it works

`main.py` is pure Python stdlib (no PIL/numpy). It rasterizes the
flat-vector scene with a tiny built-in rasterizer (polygons, rotated
ellipses, thick round-cap paths, quadratic beziers), supersampled 2x
for anti-aliasing, and encodes a 1024x1024 PNG via `zlib` + `struct`.
Fully deterministic: same bytes on every run.

Run it:

```bash
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # or a path of your choice
```
