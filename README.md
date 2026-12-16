# Sofa Fluff Denial: Pairwise Image Judge

![make.fun bounty](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1.svg)
![rank](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/qingwaUU/sofa-fluff-0751-dec16/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/qingwaUU/sofa-fluff-0751-dec16/reward.svg)

Bounty: [Sofa Fluff Denial: Pairwise Image Judge](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)

## Description

A golden retriever sits proudly — chest out, chin up, one paw raised in a
"who, me?" gesture — in the middle of an exploded teal sofa. The two torn
cushion halves lean away from the blast centre with cream lining and
stuffing spilling from their jagged tears, exposed springs show in the
bare patch behind the dog, and white fluff clouds cover the seat, the rug
and the floor, with puffs still drifting through the air. The evidence is
everywhere, including a tuft on the dog's head and one stuck to its nose,
yet its eyes look pointedly away, brows raised, mouth in a small smug
smirk. Editorial cartoon staging with big readable shapes: comedic clarity
and expressive charm over polish. Every element is drawn procedurally —
sofa, torn cushions, springs, fluff clouds and dog — by the rasterizer in
`main.py`, so the joke reads at a glance even at thumbnail size.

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
