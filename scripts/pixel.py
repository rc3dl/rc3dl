"""Shared pixel font and panel frame for the profile's SVG images."""
GREEN, PURPLE, GRAY = "#00ff9c", "#a855f7", "#9a9a9a"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace"
FONT = {
    "A": " ### /#   #/#   #/#####/#   #/#   #/#   #", "B": "#### /#   #/#   #/#### /#   #/#   #/#### ",
    "C": " ####/#    /#    /#    /#    /#    / ####", "D": "#### /#   #/#   #/#   #/#   #/#   #/#### ",
    "F": "#####/#    /#    /#### /#    /#    /#    ", "I": "#####/  #  /  #  /  #  /  #  /  #  /#####",
    "L": "#    /#    /#    /#    /#    /#    /#####", "N": "#   #/##  #/# # #/# # #/#  ##/#   #/#   #",
    "O": " ### /#   #/#   #/#   #/#   #/#   #/ ### ", "R": "#### /#   #/#   #/#### /# #  /#  # /#   #",
    "T": "#####/  #  /  #  /  #  /  #  /  #  /  #  ", "U": "#   #/#   #/#   #/#   #/#   #/#   #/ ### ",
    "V": "#   #/#   #/#   #/#   #/#   #/ # # /  #  ", "Y": "#   #/#   #/ # # /  #  /  #  /  #  /  #  ",
    "'": " #/ #/# /  /  /  /  ", " ": "   /   /   /   /   /   /   ",
}


def pixels(word, x, y, c, fill="#000"):
    d = ""
    for ch in word:
        rows = FONT[ch].split("/")
        for r, row in enumerate(rows):
            d += "".join(f"M{x + i * c:g} {y + r * c:g}h{c}v{c}h-{c}z" for i, p in enumerate(row) if p == "#")
        x += (len(rows[0]) + 1) * c
    return f'<path d="{d}" fill="{fill}"/>'


def panel(height, title, path, label, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="{height}" viewBox="0 0 900 {height}" role="img" aria-label="{label}">
<style>text{{font-family:{MONO}}}</style>
<rect width="900" height="{height}" fill="#000"/><rect width="900" height="40" fill="#fff"/>{pixels(title, 20, 12, 2.5)}
<text x="880" y="25" text-anchor="end" font-size="13">{path}</text>
{body}
<rect x=".5" y=".5" width="899" height="{height - 1}" fill="none" stroke="#fff" stroke-opacity=".5"/>
</svg>
'''
