[![make.fun · u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22)
[![rank](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22/atu098/cat-mug-denial/rank.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22/leaderboard)
[![reward](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22/atu098/cat-mug-denial/reward.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22)

# The Cat Clearly Did Not Knock Over That Mug

One square picture, drawn by a program: an orange tabby sits bolt upright
beside a freshly tipped-over coffee mug, one paw raised in oath, eyes
enormous, insisting it wasn't me -- while a trail of coffee paw-prints
walks from the puddle straight to its feet, and the raised paw is stained.

## How it works

`main.py` is pure Python standard library (no PIL, no assets). A tiny
scanline rasteriser draws flat shapes -- ellipses, polygons, thick lines,
arcs -- at twice the final size, box-downsamples for smooth edges, and
hand-encodes the PNG with `zlib` and `struct`.

## Run

```sh
python3 main.py            # writes /output/entry.png
MAKEFUN_OUTPUT_DIR=. python3 main.py   # or a directory of your choice
```

Output: `entry.png`, 1024x1024, well under 1 MiB.
