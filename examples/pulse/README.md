# How the heart beats

The [README cover](../../assets/pulse.svg) replays **295 entities for 72
fixed steps**. Each cube in the [original heart](../../tools/art.py)
has its own position, velocity, resting point and impulse. Two damped
beats travel out from the center. The thin line plots the sum of each
cell's velocity projected onto its resting position, scaled to the peak
magnitude. Its cursor follows the same simulation clock.

[Blood](main.blood) advances position and velocity in one typed
`update_with` pass. The [drawing program](../../tools/pulse.py) supplies
the formation, projects the returned 3D coordinates with the same camera
as the original artwork, and stores the screen offsets in self-contained
SVGs. There is no JavaScript, runtime server, graphics API or external font
request. The README selects a static picture for readers who prefer
reduced motion. This small illustrated scene is separate from the
[one-million-entity benchmark](../../benchmarks/results/4686d02/).

## Reproduce

From the repository root with Python 3 and Blood 0.0.23 on the path, run
`python tools/pulse.py`. To inspect or check the result using an existing
release binary, create `target` and run the following. Append `.exe` on
Windows.

```sh
blood build pulse.main --release -o target/pulse
python tools/pulse.py --program target/pulse --check
blood test --release -k pulse
```

The example accepts a binary stream on standard input. Each little-endian
record contains six signed 32-bit integers followed by an unsigned 32-bit
delay. Supply resting x, y and z coordinates in thousandths of a grid
unit, followed by the x, y and z impulse components in the same fixed
units per step. The coordinate bound is 32000, the impulse bound is 3000
and the delay is 0 through 8. Supply between 1 and 4096 complete records.

The output has 72 frames in order. Each frame has one signed 32-bit
x, y and z triple per input record in the original order, also little-endian.
The generator checks the frame length, detects motion and verifies that the
last frame settles at the initial formation.
