# The World Today — 4 December 2026

A one-image summary of the world's news on Friday 4 December 2026, drawn as
the front page of a newspaper called **The World Today**. This repository is
an entry to the make.fun competition
[Sum up 4 December's world news in one image](https://make.fun/bounty/news-image-20261204).

![Competition](https://make.fun/badge/news-image-20261204.svg)
![Rank](https://make.fun/badge/news-image-20261204/bimaadijaya007/news-image-20261204/rank.svg)
![Reward](https://make.fun/badge/news-image-20261204/bimaadijaya007/news-image-20261204/reward.svg)

## What the front page shows

- **Hero — blast at Russia's nuclear weapons lab.** An explosion and fire at
  the secret Sarov research centre killed five people; officials said a
  gunpowder charge detonated in a conventional-weapons workshop, no radiation
  leaked, and the IAEA asked for details.
- **Kyiv under fire again.** Ballistic missiles hit the capital on Friday
  evening, killing two and wounding a dozen, on a third straight day of
  Russian strikes.
- **Moscow's 'fake call' furor.** Russia circulated a bogus transcript of a
  purported Macron–Burnham call; London and Paris called it a forgery as
  Moscow summoned both ambassadors.
- **Also today.** Trump defends Nvidia's Jensen Huang · a Gaza stabilisation
  force could enter within a month · the death toll rises to 62 in
  Indonesia's Papua unrest · Venezuela's Edmundo González returns from exile.

Every claim on the page was corroborated by at least two independent news
sources before it was drawn.

## How it is made

The three illustrations (Sarov, Kyiv, and the Kremlin desk) are original
generated artwork kept in `assets/`. The page itself — masthead, headline,
panels and ticker — is typeset programmatically by `build/compose.py`
(Python + Pillow), which crops the artwork into the layout and renders all
of the text. The finished page is `entry.png`, 1024×1024.

## How it runs

The deliverable entrypoint is `main.ts` (Node 22, standard library only).
It copies `entry.png` into the output directory named by
`MAKEFUN_OUTPUT_DIR` (default `/output`) and verifies the delivered bytes
are a PNG or JPEG image under the 1 MiB competition cap. Running it twice
produces byte-identical output.

To rebuild the image from the artwork:

```sh
python3 build/compose.py
```

## License

MIT — see `LICENSE`.
