"""Generate the README cover from a real fixed-step run of examples/pulse."""

import argparse
import math
import os
from pathlib import Path
import struct
import subprocess

import art
import ink
import solid


ROOT = ink.ROOT
STEPS = 72
WIDTH, HEIGHT = 1600, 582
DURATION = "4s"
INPUT = struct.Struct("<6iI")
POINT = struct.Struct("<3i")
OUTPUT = ROOT / "assets/pulse.svg"


def formation():
    """Use the same grid and displaced corners as the original family mark."""
    cells = sorted(art.cells())
    for i, j, k in cells:
        turn = (0, 0, 0)
        x, y, z = i, j, k
        if (i, j) in art.AWAY and (i, j, k + 1) not in cells:
            dx, dy, dz, *turn = art.AWAY[i, j]
            x, y, z = i + dx, j + dy, k + dz
        rest = tuple(round(v * 1000) for v in (x, y, z))
        salt = lambda seed: ink.lattice(i + 8, j + 8, k + 3 + seed) - 0.5
        drive = (round(115 * x + 215 * salt(13)), round(103 * y + 148 * salt(7)), round(343 * z + 275 * salt(3)))
        lag = min(8, round(math.sqrt(i * i + j * j + k * k) * 0.67))
        yield (i, j, k), rest, drive, lag, turn


def simulate(program, cells):
    request = b"".join(INPUT.pack(*rest, *drive, lag) for _, rest, drive, lag, _ in cells)
    raw = subprocess.check_output([program.resolve(strict=True)], input=request, timeout=30)
    length = STEPS * len(cells) * POINT.size
    if len(raw) != length:
        raise ValueError(f"Expected {length} bytes from pulse, got {len(raw)}")
    records = list(POINT.iter_unpack(raw))
    frames = [records[i:i + len(cells)] for i in range(0, len(records), len(cells))]
    home = [cell[1] for cell in cells]
    if frames[0] != home or frames[-1] != home or not any(frame != home for frame in frames):
        raise ValueError("A pulse must move and settle at the initial formation")
    return frames


def offset(point, origin):
    return tuple(round(p - o, 1) for p, o in zip(point, origin))


def movement(values, body, frame=None):
    if frame is not None:
        x, y = values[frame]
        return f'<g transform="translate({x} {y})">{body}</g>'
    points = ";".join(f"{x:g} {y:g}" for x, y in values + [values[0]])
    return (
        f'<g class="cell"><animateTransform attributeName="transform" type="translate" '
        f'values="{points}" dur="{DURATION}" repeatCount="indefinite"/>{body}</g>'
    )


def heart(cells, frames, frame):
    scene = solid.Scene(1178, 259, 36.0, yaw=22, pitch=13, far=55, pen=0.9)
    scene.pool(7.6, 3.2, y=-6.1, at=(0.2, 0.4), seed=2)
    positions = {}
    for index, (cell, rest, _, _, turn) in enumerate(cells):
        i, j, k = cell
        home = tuple(v / 1000 for v in rest)
        origin = scene.point(home)
        offsets = [offset(scene.point(tuple(v / 1000 for v in state[index])), origin) for state in frames]
        positions[cell] = offsets
        shape = solid.box(home, (0.945,) * 3, turn)
        scene.solid(shape, tone=((i * 7 + j * 13 + k * 5) % 7 - 3) * 0.047, line=2.3)
        layer, depth, seq, drawing = scene.items[-1]
        scene.items[-1] = (layer, depth, seq, movement(offsets, drawing, frame))
    for x, y, length, width in ((-5, 1, 38, 6), (-3, 2, 69, 9), (1, 1, 83, 8),
                                (3, -1, 31, 6), (-2, -3, 40, 6), (0, -5, 37, 7)):
        k = max(c[2] for c in positions if c[:2] == (x, y))
        scene.drip((x, y - 0.48, k + 0.48), length, width, 0, layer=2)
        layer, depth, seq, drawing = scene.items[-1]
        scene.items[-1] = (layer, depth, seq, movement(positions[x, y, k], drawing, frame))
    # Keep displacement filters off the animated group. The face patterns
    # already contain the family's printed texture.
    return scene.svg().replace('<g filter="url(#run)">', "<g>")


def trace(image, frames, frame, start=94, width=655, y=433, amplitude=53):
    # Plot signed radial velocity from this run. The peaks come from the
    # damped simulation. The cursor visits one sample per fixed step.
    home = frames[0]
    speed = [0]
    for previous, current in zip(frames, frames[1:]):
        speed.append(sum((b - a) * r for left, right, base in zip(previous, current, home)
                         for a, b, r in zip(left, right, base)))
    maximum = max(map(abs, speed))
    points = [(round(start + i * width / STEPS, 1), round(y - v * amplitude / maximum, 1))
              for i, v in enumerate(speed)]
    for i in range(19):
        x = round(start + i * width / 18)
        image.body.append(f'<path d="M{x} {y - 10}v20" stroke="#45202a" stroke-width="2"/>')
    coords = " ".join(f"{x},{y}" for x, y in points)
    image.body.append(f'<polyline points="{coords}" fill="none" stroke="#f52947" '
                      'stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>')
    if frame is None:
        values = ";".join(f"{x:g} {v:g}" for x, v in points + [(start + width, y)])
        image.body.append(
            f'<g class="cursor" transform="translate({start} {y})"><animateTransform attributeName="transform" type="translate" '
            f'values="{values}" dur="{DURATION}" repeatCount="indefinite"/>'
            '<circle r="16" fill="#ed173c" opacity=".3"/><circle r="6" fill="#fff5f5"/></g>'
        )
    else:
        x, y = points[frame]
        image.body.append(f'<circle cx="{x}" cy="{y}" r="6" fill="#fff5f5"/>')


def cover(cells, frames, frame=None, small=False):
    size = (804, 414) if small else (WIDTH, HEIGHT)
    image = ink.Image(*size, "becs. A beating heart of independently simulated entities.", with_smoke=True)
    image.body.append('<style>@media(prefers-reduced-motion:reduce){.cell{transform:none!important}'
                      '.cursor{display:none}}</style>')
    if small:
        image.picture(30, 42, 112, ROOT / "assets/lockup.svg")
        image.text(34, 196, "An ECS for Blood.", 30)
        trace(image, frames, frame, start=37, width=321, y=262, amplitude=32)
        image.text(35, 337, f"{len(cells)} ENTITIES", 25, "#ff425b", "stamp")
        image.text(35, 372, f"{STEPS} FIXED STEPS", 25, "#b2aaad", "stamp")
        drawing = heart(cells, frames, frame)
        image.body.append(f'<g transform="translate(-145 44) scale(.60)">{drawing}</g>')
    else:
        image.picture(86, 90, 180, ROOT / "assets/lockup.svg")
        image.text(90, 334, "A headless ECS for Blood.", 41)
        trace(image, frames, frame)
        image.text(91, 525, f"{len(cells)} ENTITIES", 26, "#ff425b", "stamp")
        image.text(748, 525, f"{STEPS} FIXED STEPS", 26, "#aaa0a4", "stamp", end=True)
        image.body.append(heart(cells, frames, frame))
    return image


def build():
    binary = ROOT / "target" / ("pulse.exe" if os.name == "nt" else "pulse")
    binary.parent.mkdir(exist_ok=True)
    subprocess.run(["blood", "build", "pulse.main", "--release", "-o", binary], cwd=ROOT, check=True)
    return binary


def draw(program, check=False):
    cells = list(formation())
    frames = simulate(program, cells)
    for small, target in [(False, OUTPUT), (True, OUTPUT.with_name("pulse-small.svg"))]:
        svg = cover(cells, frames, small=small).svg()
        if check:
            if target.read_text(encoding="utf-8") != svg:
                raise ValueError("Stale pulse. Regenerate with python tools/pulse.py")
        else:
            target.write_text(svg, encoding="utf-8", newline="\n")
        print(target.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--program", type=Path, help="existing pulse executable")
    parser.add_argument("--check", action="store_true", help="reject a stale cover")
    args = parser.parse_args()
    draw(args.program or build(), args.check)
