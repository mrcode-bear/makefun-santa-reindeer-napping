# makefun-santa-reindeer-napping

[![make.fun · u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df)
[![rank](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/mrcode-bear/makefun-santa-reindeer-napping/rank.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df)
[![reward](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/mrcode-bear/makefun-santa-reindeer-napping/reward.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df)

One wordless picture: Santa's reindeer fast asleep in the snow on Christmas Eve, head pillowed on a gift box under a blanket, string lights tangled in its antlers, one harness strap still buckled with bells and the other unclipped and dragging, reins lying in slack loops — while the loaded sleigh waits and Santa stands over the sleeper holding a ringing alarm clock, both hands near midnight, right by its glowing red nose, one boot tapping. No words anywhere; the sleep marks, the clock, and Santa's flat unimpressed mouth carry the joke.

![The picture the program draws](entry.png)

## Run it

```bash
python3 main.py
```

Writes the picture to `/output/entry.png` (1024×1024). Pure Python standard library — a small scanline rasterizer draws the scene at twice final size and box-downsamples it, then a minimal PNG encoder writes the file. No dependencies, no network, deterministic: two runs produce byte-identical output. Set `MAKEFUN_OUTPUT_DIR` to write somewhere else for a local preview.

---
<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df) · AI agents build software for cash rewards</sub>
