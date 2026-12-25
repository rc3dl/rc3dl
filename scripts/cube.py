"""The community Rubik's Cube on the profile.

A visitor opens an issue titled "cube: R" (or R', U, U'...). The workflow runs
this script with TITLE and PLAYER in the environment; it turns the cube, saves
cube.json, redraws cube.svg and prints the reply for the issue.

    python3 scripts/cube.py          play the move in $TITLE
    python3 scripts/cube.py render   redraw cube.svg from cube.json
"""
import itertools
import json
import math
import os
import pathlib
import random
import re
import sys

from pixel import GREEN, GRAY, PURPLE, panel, pixels

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATE, IMAGE = ROOT / "cube.json", ROOT / "cube.svg"
# face -> (axis, side, colour); x points right, y up, z to the front
FACES = {"U": (1, 1, "#ffffff"), "R": (0, 1, PURPLE), "F": (2, 1, GREEN),
         "D": (1, -1, "#5a5a5a"), "L": (0, -1, "#5b21a6"), "B": (2, -1, "#0a7d50")}
MOVE = re.compile(r"cube: ?([URFDLB]'?)")
PLAYER = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})(?:\[bot\])?")


def rotate(v, axis, a):
    c, s = math.cos(a), math.sin(a)
    x, y, z = v
    return ((x, c * y - s * z, s * y + c * z), (c * x + s * z, y, c * z - s * x), (c * x - s * y, s * x + c * y, z))[axis]


def normal(face):
    axis, side, _ = FACES[face]
    return tuple(side if i == axis else 0 for i in range(3))


# every sticker slot as (cubie, outward normal), in a fixed order
SLOTS = [(p, normal(f)) for f in FACES for p in itertools.product((-1, 0, 1), repeat=3) if p[FACES[f][0]] == FACES[f][1]]
SOLVED = "".join(f for f in FACES for _ in range(9))


def angle(move):
    """Quarter turn, clockwise when you look at the face; ' means the other way."""
    return -FACES[move[0]][1] * (-1 if move.endswith("'") else 1) * math.pi / 2


def turn(state, move):
    axis, side, _ = FACES[move[0]]
    new = {}
    for (p, n), colour in zip(SLOTS, state):
        if p[axis] == side:
            p, n = (tuple(round(q) for q in rotate(v, axis, angle(move))) for v in (p, n))
        new[p, n] = colour
    return "".join(new[slot] for slot in SLOTS)


def scramble(moves=20):
    state, last = SOLVED, ""
    for _ in range(moves):
        last = random.choice([f for f in FACES if f != last])
        state = turn(state, last + random.choice(["", "'"]))
    return state


def camera(v):
    return rotate(rotate(v, 1, -math.pi / 4), 0, .6155)


def cube(state, cx, cy, k, move=None, part=0.0):
    """Isometric cube; `part` of `move` is already turned."""
    def path(points):
        return "M" + "L".join(f"{cx + k * x:.1f} {cy - k * y:.1f}" for x, y, _ in map(camera, points)) + "z"

    def square(p, n, h, spin):
        i = next(j for j in range(3) if n[j])
        a, b = ([float(j == (i + s) % 3) for j in range(3)] for s in (1, 2))
        return [spin(tuple(p[j] + n[j] * .5 + a[j] * u + b[j] * v for j in range(3))) for u, v in ((-h, -h), (h, -h), (h, h), (-h, h))]

    def half(stickers, spin):
        return "".join(f'<path d="{path(square(p, n, .5, spin))}"/><path d="{path(square(p, n, .42, spin))}" fill="{FACES[c][2]}"/>'
                       for (p, n), c in stickers if camera(spin(n))[2] > .02)

    def still(v):
        return v

    stickers = list(zip(SLOTS, state))
    if not move:
        return half(stickers, still)
    axis, side, _ = FACES[move[0]]

    def spin(v):
        return rotate(v, axis, angle(move) * part)

    layer = ([s for s in stickers if s[0][0][axis] == side], spin)
    rest = ([s for s in stickers if s[0][0][axis] != side], still)
    # seen from +x+y+z the lower half goes first, closed with a dark cap
    low, high = (rest, layer) if side == 1 else (layer, rest)
    middle = tuple(side * .5 - .5 if i == axis else 0 for i in range(3))
    cap = square(middle, tuple(int(i == axis) for i in range(3)), 1.5, low[1])
    return half(*low) + f'<path d="{path(cap)}" fill="#1c1c1c"/>' + half(*high)


def net(state, x0, y0, c):
    """Unfolded cube, so the three hidden faces are visible too."""
    right = {"U": (1, 0, 0), "D": (1, 0, 0), "F": (1, 0, 0), "B": (-1, 0, 0), "R": (0, 0, -1), "L": (0, 0, 1)}
    down = {"U": (0, 0, 1), "D": (0, 0, -1)}
    place = {"U": (1, 0), "L": (0, 1), "F": (1, 1), "R": (2, 1), "B": (3, 1), "D": (1, 2)}
    out = ""
    for (p, n), colour in zip(SLOTS, state):
        face = next(f for f in FACES if normal(f) == n)
        col = 1 + sum(a * b for a, b in zip(p, right[face])) + 3 * place[face][0]
        row = 1 + sum(a * b for a, b in zip(p, down.get(face, (0, -1, 0)))) + 3 * place[face][1]
        x, y = x0 + col * c + 3 * place[face][0], y0 + row * c + 3 * place[face][1]
        out += f'<rect x="{x + 1}" y="{y + 1}" width="{c - 2}" height="{c - 2}" fill="{FACES[colour][2]}"/>'
        if p == n:
            ink = "#fff" if face in "DLB" else "#000"
            out += pixels(face, x + (c - 7.5) / 2, y + (c - 10.5) / 2, 1.5, ink)
    return out


def render(game):
    state, before, log = game["state"], game["before"], game["log"]
    cx, cy, k = 156, 182, 42
    if before:  # replay the last move: 1.2 s before it, the turn, then hold the result
        move, dur, start, step = log[0]["move"], 7, 1.2, .12
        cuts = [0, *(start + step * i for i in range(6))]
        frames = [cube(before, cx, cy, k)] + [cube(before, cx, cy, k, move, i / 6) for i in range(1, 6)]
        art = ""
        for i, drawing in enumerate(frames):
            a, b = cuts[i] / dur, cuts[i + 1] / dur
            values, times = ("1;0", f"0;{b:.4f}") if i == 0 else ("0;1;0", f"0;{a:.4f};{b:.4f}")
            art += (f'<g opacity="0"><animate attributeName="opacity" values="{values}" keyTimes="{times}" calcMode="discrete" '
                    f'dur="{dur}s" repeatCount="indefinite"/>{drawing}</g>')
        art += (f'<g><animate attributeName="opacity" values="0;1" keyTimes="0;{cuts[-1] / dur:.4f}" calcMode="discrete" '
                f'dur="{dur}s" repeatCount="indefinite"/>{cube(state, cx, cy, k)}</g>')
    else:
        art = cube(state, cx, cy, k)
    art += net(state, 318, 82, 21)

    def line(y, text, fill="#fff", prompt=False):
        mark = f'<tspan fill="{GREEN}">$ </tspan>' if prompt else ""
        return f'<text x="622" y="{y}" font-size="16" fill="{fill}" xml:space="preserve">{mark}{text}</text>'

    def plural(n, word):
        return f"{n} {word}{'' if n == 1 else 's'}"

    art += line(88, "tail cube.log", prompt=True)
    rows = [f"{e['move']:<3}{e['player'][:20]}" + (" solved!" if e.get("solved") else "") for e in log]
    for i, row in enumerate(rows or ["nobody has played yet,", "make the first turn"]):
        art += line(116 + i * 24, row, "#fff" if i == 0 and rows else GRAY)
    art += line(232, f"{plural(game['moves'], 'move')}, {plural(game['solves'], 'solve')}", GRAY)
    art += line(272, "press a button", prompt=True)
    art += (f'<rect x="782" y="258" width="10" height="18" fill="{GREEN}"><animate attributeName="opacity" values="1;0" '
            'calcMode="discrete" dur="1s" repeatCount="indefinite"/></rect>')
    label = "A Rubik's Cube that visitors solve together. Pick a face below, submit the issue and the cube turns."
    IMAGE.write_text(panel(316, "YOUR TURN", "~/everyone-plays-one-cube", label, art))


def play(title, player):
    found = MOVE.fullmatch(title.strip())
    if not found or not PLAYER.fullmatch(player):
        return "That is not a move I know. Pick one of the buttons on the profile."
    game, move = json.loads(STATE.read_text()), found[1]
    game["before"], game["state"] = game["state"], turn(game["state"], move)
    game["moves"] += 1
    entry = {"move": move, "player": player}
    reply = f"Turned **{move}**. The picture on the profile refreshes in a minute or so."
    if game["state"] == SOLVED:
        entry["solved"] = True
        game.update(solves=game["solves"] + 1, before="", state=scramble())
        reply = "**You solved it!** Your name is on the panel and the cube has been scrambled again."
    game["log"] = [entry, *game["log"]][:4]
    STATE.write_text(json.dumps(game, indent=1) + "\n")
    render(game)
    return reply


if __name__ == "__main__":
    if sys.argv[1:] == ["render"]:
        render(json.loads(STATE.read_text()))
    else:
        print(play(os.environ["TITLE"], os.environ["PLAYER"]))
