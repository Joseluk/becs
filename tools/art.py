"""What `tools/cards.py` draws of becs: a heart made of boxes, as a world is made of entities."""
from solid import Scene, box

NAME = "becs"
TITLE = "becs: a heart made of boxes, with blood"
LAST = [["ECS"], " in Blood. 120 ticks on one thread."]


def social_lines(ms):
    return [["One million entities."], ["90 million position updates."], [[f"{ms:.3f}"], " ms median."]]

HEART = [
    "..###...###..",
    ".#####.#####.",
    "#############",
    "#############",
    "#############",
    ".###########.",
    "..#########..",
    "...#######...",
    "....#####....",
    ".....###.....",
    "......#......",
]
# The boxes that leave the heart: how far each has gone, and how it has turned.
AWAY = {(5, 3): (2.6, 2.1, 0.6, 20, 35, -30), (4, 4): (0.9, 1.5, 0.8, 12, -18, 16), (5, 4): (3.4, 0.2, 0.4, -25, 20, 35), (6, 3): (1.5, 0.5, 0.6, 8, 24, -12)}


def cells():
    """Where there is a box: right, up and towards the camera. The heart is thicker away from its edge."""
    filled = {(i - 6, 5 - j) for j, row in enumerate(HEART) for i, c in enumerate(row) if c == "#"}
    for i, j in filled:
        edge = next(d for d in range(1, 9) if any((i + a, j + b) not in filled for a in range(-d, d + 1) for b in range(-d, d + 1) if abs(a) + abs(b) == d))
        for l in range(-min(2, edge - 1), min(2, edge - 1) + 1):
            yield i, j, l


def picture(x, y, k):
    scene = Scene(x - 14, y + 4, 32.5 * k, yaw=22, pitch=13, far=48, pen=0.9 * k)
    here = {c for c in cells() if c[:2] not in AWAY}
    for i, j, l in sorted(here):
        # What others cover on every side that shows is not drawn.
        if not {(i + 1, j, l), (i, j + 1, l), (i, j, l + 1)} <= here:
            scene.solid(box((i, j, l), (0.97,) * 3), tone=((i * 7 + j * 13 + l * 5) % 7 - 3) * 0.045, line=2.6)
    for (i, j), (a, b, c, *turn) in AWAY.items():
        scene.solid(box((i + a, j + b, c), (0.97,) * 3, turn), tone=0.1, line=2.6, layer=1)
    for across, up, length, width in ((-5, 1, 40, 7), (-3, 2, 74, 9), (-1, 0, 34, 6), (1, 1, 92, 9), (3, -1, 30, 6), (-2, -3, 44, 7), (0, -5, 40, 8)):
        near = max(l for i, j, l in here if (i, j) == (across, up))
        scene.drip((across, up - 0.5, near + 0.5), length, width, 0, layer=2)
    scene.pool(7.2, 3.2, y=-6.4, at=(0.3, 0.4), seed=2)
    return scene.svg()


def mark():
    scene = Scene(47, 46, 18.6, yaw=24, pitch=20, far=400, flat=True, pen=0.62)
    for j, row in ((1, (-1, 1)), (0, (-2, -1, 0, 1, 2)), (-1, (-1, 0, 1)), (-2, (0,))):
        for i in row:
            scene.solid(box((i, j + 0.5, 0), (1, 1, 1.1)), tone=0.12)
    for at, length, width in (((-2.0, 0.0, 0.55), 19, 6.4), ((0.02, -2.0, 0.55), 11, 6.2), ((1.0, -1.0, 0.55), 22, 6.4)):
        scene.drip(at, length, width, 0, layer=1)
    return scene.svg()
