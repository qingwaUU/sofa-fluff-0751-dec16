# Sofa Fluff Denial: Pairwise Image Judge

![make.fun bounty](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1.svg)
![rank](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/qingwaUU/sofa-fluff-0751-dec16/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/qingwaUU/sofa-fluff-0751-dec16/reward.svg)

Bounty: [Sofa Fluff Denial: Pairwise Image Judge](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)

## Description

A giant golden retriever sits proudly in a mountain of exploded sofa
cushion fluff, wearing a torn sofa-fabric hero cape, eyes closed in smug
pride, one paw pressed to his chest and the other presenting the
wreckage. His speech bubble says it all: "I SAVED YOU FROM IT." The teal
sofa halves are splayed outward with rolled armrests, jagged tears,
cream lining, exposed springs and stuffing still bursting out, while
the hero sits in one huge connected fluff mountain with his hind paws
poking out and a tuft of evidence stuck on his head. Deep plum wall,
bold ink outlines and big readable shapes: comedic clarity and
expressive charm over polish, so the joke reads at a glance even at
thumbnail size. Every element is drawn procedurally — sofa wreckage,
springs, fluff mountain, cape and dog — by the rasterizer in `main.py`,
rendered at 2x and box-downsampled for smooth edges.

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
