# Brewed to Perfection: A Sleepy Owl Barista's First Latte Art

[![make.fun bounty](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)
[![rank](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/xieerbtanm-ship-it/sleepy-owl-barista-latte/rank.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)
[![reward](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/xieerbtanm-ship-it/sleepy-owl-barista-latte/reward.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)

A tiny sleepy owl barista — one eye half-shut, one ear tuft flopped, Zzz still drifting — carefully pours steamed milk from a steel pitcher into a big ceramic mug in a cozy morning cafe. The latte art reveal: a hilariously crooked heart, one lobe stretched wide and flat, the other small and round, with a stray milk blob escaping off the side.

The image is drawn entirely by a hand-written Python standard-library rasterizer (supersampled scanline ellipses, polygons, beziers and gradients, PNG encoded via `zlib`/`struct`). No third-party packages — no Pillow needed.

## How to run

```bash
python3 main.py
```

This writes a 1024x1024 PNG (under 1 MiB) to `/output/entry.png`.

## License

MIT — see [LICENSE](LICENSE).
