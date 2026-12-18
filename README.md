# Ho Ho No. — Santa Paws and the Exploded Sofa

![make.fun bounty](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1.svg)
![rank](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/qingwaUU/sofa-fluff-0751-dec16/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/qingwaUU/sofa-fluff-0751-dec16/reward.svg)

Bounty: [Sofa Fluff Denial: Pairwise Image Judge](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)

## Description

Christmas week, and the golden retriever has redecorated. He sits
proudly upright in the exploded stuffing of a red three-seat sofa —
back cushions, rolled arms, the centre cushion torn open with
springs and lining bursting out beside him — wearing the cushion
fluff as a Santa beard and a floppy cushion-fabric Santa hat. Eyes
open, side-glancing at the viewer under raised innocent brows, one
paw raised in a shrug, the other holding the NAUGHTY list with
SOFA crossed out in red. His speech bubble says it all: "HO HO
NO." Garland lights, a bone portrait knocked crooked by the blast,
airborne tufts still settling, and the evidence (cushion button,
zipper, fabric scrap) buried in the fluff drift he is sitting in.
Bold ink outlines and big readable shapes: the joke reads at a
glance, even at thumbnail size. Every element is drawn
procedurally by the rasterizer in `main.py`, rendered at 2x and
box-downsampled for smooth edges.

## Run

```sh
python3 main.py
```

Writes `/output/entry.png` — a 1024×1024 PNG (≤ 1 MiB). Pure Python
standard library only (`math` / `os` / `struct` / `zlib`) with a
hand-written PNG encoder and a small rasterizer (filled ellipses,
polygons, rounded rectangles, thick lines, arcs); no Pillow or other
third-party packages. Output is deterministic: identical bytes every run.
For local testing, set `OUTPUT_PATH` to write somewhere else.

## License

MIT — see [LICENSE](LICENSE).
