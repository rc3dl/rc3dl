"""Draws activity.svg from the real commit history of the public repos below.

Usage: python3 scripts/activity.py
Commits are de-duplicated by SHA, so repos that share history count once.
"""
import datetime as dt
import pathlib
import subprocess
import tempfile

OWNER = AUTHOR = "rc3dl"
REPOS = ["Fiao.test", "Fia-O", "I.P.T.CH", "P.P.S", "rc3dl"]
WEEKS = 26
OUT = pathlib.Path(__file__).resolve().parent.parent / "activity.svg"
PANAMA = dt.timezone(dt.timedelta(hours=-5))
GREEN, PURPLE = "#00ff9c", "#a855f7"
LEVELS = ["#000", "#4a4a4a", "#8a8a8a", "#ffffff", GREEN]
FONT = {
    "A": " ### /#   #/#   #/#####/#   #/#   #/#   #", "C": " ####/#    /#    /#    /#    /#    / ####",
    "T": "#####/  #  /  #  /  #  /  #  /  #  /  #  ", "I": "#####/  #  /  #  /  #  /  #  /  #  /#####",
    "V": "#   #/#   #/#   #/#   #/#   #/ # # /  #  ", "Y": "#   #/#   #/ # # /  #  /  #  /  #  /  #  ",
}


def commits():
    seen = {}
    with tempfile.TemporaryDirectory() as tmp:
        for repo in REPOS:
            path = f"{tmp}/{repo}"
            subprocess.run(["git", "clone", "-q", "--bare", "--filter=blob:none",
                            f"https://github.com/{OWNER}/{repo}", path], check=True)
            log = subprocess.run(["git", "-C", path, "log", "HEAD", "--format=%H|%at|%an"],
                                 check=True, capture_output=True, text=True).stdout
            for line in log.splitlines():
                sha, stamp, name = line.split("|", 2)
                if name == AUTHOR:
                    seen[sha] = dt.datetime.fromtimestamp(int(stamp), PANAMA).date()
    return seen.values()


def pixels(word, x, y, c):
    d = ""
    for ch in word:
        for r, row in enumerate(FONT[ch].split("/")):
            d += "".join(f"M{x + i * c:g} {y + r * c:g}h{c}v{c}h-{c}z" for i, p in enumerate(row) if p == "#")
        x += 6 * c
    return f'<path d="{d}"/>'


def draw(days, today):
    count = {}
    for day in days:
        count[day] = count.get(day, 0) + 1
    start = today - dt.timedelta(days=(today.weekday() + 1) % 7 + 7 * (WEEKS - 1))
    count = {d: n for d, n in count.items() if start <= d <= today}
    top = max(count.values(), default=0)
    best = max(count, key=count.get) if count else None
    pitch, left, up = 22, 34, 78
    cells, months, last = "", "", None
    for w in range(WEEKS):
        col = ""
        for i in range(7):
            day = start + dt.timedelta(days=7 * w + i)
            if day > today:
                break
            n = count.get(day, 0)
            level = 0 if not n else 4 if day == best else 1 + (n > 4) + (n > 15)
            x, y = left + w * pitch, up + i * pitch
            pulse = (f'<animate attributeName="fill" values="{GREEN};{PURPLE}" calcMode="discrete" dur="1.6s" '
                     'repeatCount="indefinite"/>') if day == best else ""
            stroke = "" if n else ' stroke="#333"'
            col += f'<rect x="{x}.5" y="{y}.5" width="16" height="16" fill="{LEVELS[level]}"{stroke}>{pulse}</rect>'
        first = start + dt.timedelta(days=7 * w)
        if first.month != last and w < WEEKS - 1:
            if last is not None or first.day <= 7:
                months += f'<text x="{left + w * pitch}" y="66" font-size="13" fill="#9a9a9a">{first:%b}</text>'
            last = first.month
        t = .2 + w * .06
        cells += (f'<g>{col}<animate attributeName="opacity" values="0;0;1" keyTimes="0;{t / (t + .1):.3f};1" '
                  f'calcMode="discrete" dur="{t + .1:.2f}s" fill="freeze"/></g>')
    scan = ";".join(str(left - 3 + w * pitch) for w in range(WEEKS))
    lines = [("git log --mine", True), (f"{sum(count.values())} commits", False),
             (f"{len(count)} active days", False),
             (f"best: {top} on {best:%b} {best.day}" if best else "ready to start", False)]
    text = ""
    for i, (s, prompt) in enumerate(lines):
        mark = f'<tspan fill="{GREEN}">$ </tspan>' if prompt else ""
        text += f'<text x="636" y="{96 + i * 32}" font-size="17" fill="{"#fff" if prompt else "#9a9a9a"}" xml:space="preserve">{mark}{s}</text>'
    label = f"Activity in my public projects, last {WEEKS} weeks: {sum(count.values())} commits on {len(count)} days."
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="252" viewBox="0 0 900 252" role="img" aria-label="{label}">
<style>text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace}}</style>
<rect width="900" height="252" fill="#000"/><rect width="900" height="40" fill="#fff"/>{pixels("ACTIVITY", 20, 12, 2.5)}
<text x="880" y="25" text-anchor="end" font-size="13">~/last-{WEEKS}-weeks</text>
{months}{cells}
<rect x="{left - 3}" y="{up - 3}" width="23" height="{7 * pitch + 1}" fill="none" stroke="{GREEN}" stroke-width="2"><animate attributeName="x" values="{scan}" calcMode="discrete" dur="5.2s" repeatCount="indefinite"/></rect>
{text}
<rect x=".5" y=".5" width="899" height="251" fill="none" stroke="#fff" stroke-opacity=".5"/>
</svg>
'''


if __name__ == "__main__":
    OUT.write_text(draw(commits(), dt.datetime.now(PANAMA).date()))
