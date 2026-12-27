"""Render checked, revision-specific benchmark SVGs with the project's ink and fonts."""

import argparse
import math
from statistics import median
import sys

import ink

ROOT = ink.ROOT
sys.path.insert(0, str(ROOT / "benchmarks"))
import report

REVISION = "9106389"
SAMPLES = ROOT / "benchmarks" / "results" / REVISION
NAMES = {"becs": "becs", "bevy": "Bevy ECS", "flecs": "Flecs", "entt": "EnTT"}
SCENES = [
    ("movement-100k", "Movement", 100_000, 9),
    ("movement-1m", "Movement", 1_000_000, 5),
    ("fragmented", "128 archetypes", 100_000, 8),
    ("sparse", "Sparse churn", 100_000, 8),
    ("relations", "Retargeting", 100_000, 8),
]
TICKS = 120
BRIGHT = "#ff435a"
MUTED = "#b0aaad"
RULE = "#40383c"
W, LEFT, RIGHT = 1600, 76, 1524


def medians():
    result = {}
    for name, _, n, expected_rounds in SCENES:
        rounds, groups = report.read_clients(SAMPLES, name, n, TICKS)
        if rounds != expected_rounds:
            raise ValueError(f"{name} requires {expected_rounds} complete rounds")
        result[name] = {app: median(sample[3] for sample in values) for app, values in groups.items()}
        if min(result[name].values()) <= 0:
            raise ValueError(f"{name} has a nonpositive median duration")
    return result


def line(image, x, y, x2, y2, color=RULE, width=2):
    image.body.append(f'<path d="M{x} {y}L{x2} {y2}" stroke="{color}" stroke-width="{width}"/>')


def rect(image, x, y, width, height, color):
    image.body.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{width:.2f}" height="{height}" fill="{color}"/>')


def heading(image, name, note):
    for i in range(3):
        x = LEFT + i * 14
        image.body.append(f'<path fill="{ink.RED}" d="M{x} 67l9-21h8l-9 21Z"/>')
    image.text(136, 66, name.upper(), 26, BRIGHT, "stamp")
    image.text(RIGHT, 66, note, 26, MUTED, end=True)


def movement_rates(times):
    n = next(n for name, _, n, _ in SCENES if name == "movement-1m")
    matches = report.movement(n, TICKS)[2]
    updates = matches * TICKS
    rates = {name: updates / ns for name, ns in times.items()}  # billion updates per second
    return matches, updates, rates


def motion(times):
    matches, updates, rates = movement_rates(times)
    image = ink.Image(W, 848, "One million entities. Movement throughput and total median time.")
    heading(image, "becs / motion", "1,000,000 entities  /  120 ticks  /  1 thread")
    title = f"{updates:,} updates in "
    end = image.text(LEFT, 163, title, 62, ink.WHITE, "stamp")
    end = image.stamp(end, 163, f"{times['becs'] / 1e6:.3f}", 62)
    image.text(end + 18, 163, "ms", 62, ink.WHITE, "stamp")
    image.picture(1401, 86, 107, ROOT / "assets/icon.svg")
    line(image, LEFT, 216, RIGHT, 216)
    image.text(LEFT, 269, "Library", 27, MUTED)
    image.text(345, 269, "Updates per second", 27, MUTED)
    image.text(RIGHT, 269, "Total time", 27, MUTED, end=True)
    grain = ink.blood(96, 42, 3)
    image.body.append(
        '<defs><pattern id="wet" width="192" height="84" patternUnits="userSpaceOnUse">'
        '<rect width="192" height="84" fill="#96102a"/>'
        f'<image width="192" height="84" style="image-rendering:pixelated" href="{grain}"/>'
        '</pattern><pattern id="print" width="9" height="9" patternUnits="userSpaceOnUse">'
        '<rect width="9" height="9" fill="#756f73"/>'
        '<path d="M0 9L9 0" stroke="#969196" stroke-width="2"/></pattern></defs>'
    )
    axis = math.ceil(max(rates.values()))
    for tick in range(0, axis + 1):
        x = round(345 + 725 * tick / axis)
        line(image, x, 300, x, 624, "#443a3f" if tick % 2 == 0 else "#2b2629")
    for row, name in enumerate(sorted(times, key=times.get)):
        y = 341 + row * 81
        main = name == "becs"
        color = BRIGHT if main else ink.WHITE
        image.text(LEFT, y + 13, NAMES[name], 42, color, "stamp" if main else "text")
        width = 725 * rates[name] / axis
        rect(image, 345, y - 21, width, 42, "url(#wet)" if main else "url(#print)")
        rect(image, 345 + width - 4, y - 21, 4, 42, BRIGHT if main else "#bdb9b9")
        image.text(1256, y + 13, f"{rates[name]:.2f}B", 39, color, "stamp", end=True)
        image.text(RIGHT, y + 13, f"{times[name] / 1e6:.3f} ms", 37, color,
                   "stamp" if main else "text", end=True)
    line(image, LEFT, 650, RIGHT, 650)
    image.text(LEFT, 717, "becs", 38, BRIGHT, "stamp")
    for x, name in zip((282, 743, 1160), ("bevy", "flecs", "entt")):
        ratio = rates["becs"] / rates[name]
        end = image.text(x, 717, f"{ratio:.2f}×", 39, ink.WHITE, "stamp")
        image.text(end + 9, 717, f"vs {NAMES[name]}", 32, MUTED)
    line(image, LEFT, 757, RIGHT, 757)
    image.text(LEFT, 810, f"{matches:,} matches per tick  /  5 runs  /  median", 26, MUTED)
    image.text(RIGHT, 810, f"Windows x64  /  {REVISION}", 26, MUTED, end=True)
    return image


def symbol(image, x, y, name):
    """Small geometric keys for movement, table columns, membership and edges."""
    if name.startswith("movement"):
        for i in range(3):
            offset = 11 * (1 - abs(i - 1))
            line(image, x + offset, y + i * 12 - 12, x + offset + 26, y + i * 12 - 12, BRIGHT, 4)
            rect(image, x + 31 + offset, y + i * 12 - 16, 8, 8, BRIGHT)
    elif name == "relations":
        for dx, dy in ((36, -14), (36, 14)):
            line(image, x + 5, y, x + dx, y + dy, BRIGHT, 4)
            rect(image, x + dx - 6, y + dy - 6, 12, 12, BRIGHT)
        rect(image, x - 1, y - 6, 12, 12, BRIGHT)
    else:
        for i in range(4):
            for j in range(3):
                hot = name == "fragmented" or (i + 2 * j) % 3 == 0
                rect(image, x + 12 * i, y - 16 + 12 * j, 9, 9, BRIGHT if hot else "#52222b")


def comparison(times):
    image = ink.Image(W, 782, "Five checked ECS workloads. Median edit plus step times in milliseconds.")
    heading(image, "Comparisons", "Median milliseconds  /  lower is better")
    wins = sum(group["becs"] == min(group.values()) for group in times.values())
    end = image.text(LEFT, 163, "becs led ", 58, ink.WHITE, "stamp")
    end = image.stamp(end, 163, f"{wins} of {len(SCENES)}", 58)
    image.text(end + 17, 163, "cases", 58, ink.WHITE, "stamp")
    image.text(RIGHT, 161, "120 ticks  /  1 thread", 30, MUTED, end=True)
    line(image, LEFT, 214, RIGHT, 214)
    image.text(LEFT, 269, "Workload", 27, MUTED)
    image.text(640, 269, "Entities", 27, MUTED, end=True)
    for i, app in enumerate(NAMES):
        color = BRIGHT if app == "becs" else ink.WHITE
        image.text(843 + i * 216, 269, NAMES[app], 32, color, "stamp", end=True)
    for row, (name, title, n, _) in enumerate(SCENES):
        y = 332 + row * 76
        values = times[name]
        fastest = min(values.values())
        symbol(image, LEFT + 2, y, name)
        image.text(146, y + 12, title, 35, ink.WHITE)
        image.text(640, y + 12, "1M" if n == 1_000_000 else "100k", 33, MUTED, end=True)
        for i, app in enumerate(NAMES):
            x = 843 + i * 216
            value = values[app]
            win = value == fastest
            if win:
                rect(image, x - 170, y - 27, 184, 54, ink.RED)
            color = ink.BLACK if win else ink.WHITE
            image.text(x, y + 12, f"{value / 1e6:.3f}", 35, color, "stamp" if win else "text", end=True)
        if row + 1 < len(SCENES):
            line(image, LEFT, y + 38, RIGHT, y + 38, "#2c272a")
    line(image, LEFT, 696, RIGHT, 696)
    rect(image, LEFT, 731, 22, 22, ink.RED)
    image.text(115, 751, "Fastest in row", 26, ink.WHITE)
    image.text(RIGHT, 751, "Edits + steps  /  excludes setup  /  Windows x64", 26, MUTED, end=True)
    return image


def small_motion(times):
    """Reflow the labels above their bars for narrow screens."""
    _, updates, rates = movement_rates(times)
    image = ink.Image(780, 804, "Movement throughput on one thread. One million entities.")
    image.text(36, 57, "BECS / 1M ENTITIES", 27, BRIGHT, "stamp")
    image.text(744, 57, "120 ticks", 27, MUTED, end=True)
    x = image.text(36, 131, f"{updates // 1_000_000}M updates in ", 43, ink.WHITE, "stamp")
    x = image.stamp(x, 131, f"{times['becs'] / 1e6:.3f}", 43)
    image.text(x + 13, 131, "ms", 43, ink.WHITE, "stamp")
    line(image, 36, 175, 744, 175)
    for row, name in enumerate(sorted(times, key=times.get)):
        y = 235 + row * 113
        main = name == "becs"
        color = BRIGHT if main else ink.WHITE
        image.text(36, y, NAMES[name], 37, color, "stamp")
        image.text(468, y, f"{rates[name]:.2f}B/s", 33, color, "stamp", end=True)
        image.text(744, y, f"{times[name] / 1e6:.3f} ms", 32, color, end=True)
        rect(image, 36, y + 22, 708, 34, "#2c2528")
        rect(image, 36, y + 22, 708 * rates[name] / max(rates.values()), 34, ink.RED if main else "#9d9699")
    line(image, 36, 666, 744, 666)
    image.text(36, 717, "B/s = billion updates per second", 28, ink.WHITE)
    image.text(36, 765, "1 thread  /  5 runs  /  Windows x64", 27, MUTED)
    return image


def small_comparison(times):
    image = ink.Image(810, 895, "Median times in milliseconds for 120 ticks on one thread.")
    image.text(32, 54, "120 TICKS / MEDIAN MS", 28, BRIGHT, "stamp")
    image.text(778, 54, "1 thread", 27, MUTED, end=True)
    x = image.text(32, 132, "becs led ", 49, ink.WHITE, "stamp")
    wins = sum(group["becs"] == min(group.values()) for group in times.values())
    x = image.stamp(x, 132, f"{wins} of {len(SCENES)}", 49)
    image.text(x + 17, 132, "cases", 49, ink.WHITE, "stamp")
    for i, app in enumerate(NAMES):
        image.text(194 + i * 193, 212, NAMES[app], 30, BRIGHT if i == 0 else ink.WHITE, "stamp", end=True)
    for row, (name, title, n, _) in enumerate(SCENES):
        y = 277 + row * 116
        line(image, 32, y - 41, 778, y - 41)
        image.text(32, y, title, 30, ink.WHITE)
        image.text(778, y, "1M entities" if n == 1_000_000 else "100k entities", 27, MUTED, end=True)
        for i, app in enumerate(NAMES):
            x = 194 + i * 193
            value = times[name][app]
            win = value == min(times[name].values())
            if win:
                rect(image, x - 160, y + 16, 170, 47, ink.RED)
            image.text(x, y + 50, f"{value / 1e6:.3f}", 33, ink.BLACK if win else ink.WHITE,
                       "stamp" if win else "text", end=True)
    rect(image, 32, 844, 22, 22, ink.RED)
    image.text(72, 865, "Best time", 28, ink.WHITE)
    image.text(778, 865, "Setup excluded", 28, MUTED, end=True)
    return image


def figures():
    data = medians()
    return {
        "speed-movement.svg": motion(data["movement-1m"]),
        "speed-workloads.svg": comparison(data),
        "speed-movement-small.svg": small_motion(data["movement-1m"]),
        "speed-workloads-small.svg": small_comparison(data),
    }


def draw(check=False):
    for name, image in figures().items():
        path = ROOT / "assets" / name
        svg = image.svg()
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != svg:
                raise ValueError(f"Stale figure: {path.name}. Run python tools/charts.py")
        else:
            path.write_text(svg, encoding="utf-8", newline="\n")
        print(path.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="reject stale chart files")
    draw(check=parser.parse_args().check)
