"""Pixel sprites as text: one letter per pixel, '.' empty. An outline is added around every sprite automatically."""

PALETTE = {
    "O": "#E2682F", "R": "#B8472C", "H": "#F2904F",  # fox orange, shade, light
    "C": "#F7EAD5", "W": "#FFFFFF", "K": "#3A2C38",  # cream, white, dark socks
    "o": "#2A2234",  # ink: outline, eyes, nose
    "P": "#343A52", "G": "#4D5675", "Y": "#F4A73B",  # penguin coat, sheen, beak and feet
    "L": "#4E9B57", "D": "#2F6E3E", "F": "#F2C94C",  # leaf, dark leaf, flower heart
}
OUTLINE = "#2A2234"
# the fox in a play bow: chest down, front legs stretched forward, rump up

FOX = """
...................OOOO.....
.......O.........OOOOOOOO...
...O..OCO......OOOOOOOOOOR..
..OCO.OCO....OOOOOOOOOOOORR.
..OCOOOCOO.OOOOOOOOOOOOOORR.
..OOOOOOOOOOOOOOOOOOOOOOORRR
.OOOOoOOOOOOOOOOOOOOOOOORRRR
OOOOOOOOOOOOOOOOOOOCCC.RRRRR
oCCCOOOOOOOCCCCCCCC....RRRRR
.CCCCCOOOCCCCCCC.......RKKRK
..CCCCCCCCCCC..........KK.KK
.......CCCC............KK.KK
....KKKKKKKKK..........KK.KK
...KKKKKKKKKK.........KKK.KKK
"""

TAILS = [  # the tail from the rump, three steps of a wag
"""
.....WW.
....WWWW
....CWWW
...OOCC.
...OOO..
..OOO...
.OOO....
OOO.....
OO......
""",
"""
...WW...
..WWWW..
..CWWW..
..OOCC..
..OOO...
..OOO...
.OOO....
OOO.....
OO......
""",
"""
........
.......W
.....WWW
....CWWW
...OOCC.
..OOOO..
.OOOO...
OOOO....
OO......
""",
]

PENGUIN = """
...PPPP....
..PGGPPP...
.PGPPPWo...
.PPPPPPPYY.
.PPPPPPPY..
.PPPWWWWP..
PPPWWWWWWP.
PP.WWWWWW.P
P..WWWWWW..
...WWWWWW..
...WWWWWW..
....WWWW...
...YY..YY..
"""

PENGUIN_UP = """
...PPPP....
..PGGPPP...
.PGPPPWo...
.PPPPPPPYY.
.PPPPPPPYY.
PPPPWWWWP.P
P.PWWWWWWPP
...WWWWWW..
...WWWWWW..
...WWWWWW..
...WWWWWW..
....WWWW...
...YY..YY..
"""

NOTE = """
..o..
..oo.
..o.o
..o..
ooo..
oo...
"""

FLOWER = ["""
..W.W..
.WWWWW.
WWWFWWW
.WWWWW.
...L...
.LLL.L.
..LLLL.
""", """
...W.W.
..WWWWW
.WWWFWW
..WWWWW
...L...
.LLL.L.
..LLLL.
"""]

SPROUT = ["""
L...L
LL.LL
.LDL.
..D..
""", """
.L..L
LL.LL
.LDL.
..D..
"""]

TICK = """
o
o
"""


def grid(text: str) -> list[str]:
    rows = text.strip("\n").split("\n")
    w = max(map(len, rows))
    return [r.ljust(w, ".") for r in rows]


def draw(canvas: dict, text: str, x: int, y: int, outline=True):
    """Paint a sprite into canvas {(x, y): colour}, with a one-pixel outline round its filled pixels."""
    rows = grid(text)
    cells = {(x + c, y + r): PALETTE[ch] for r, row in enumerate(rows) for c, ch in enumerate(row) if ch != "."}
    if outline:
        for cx, cy in list(cells):
            for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                if (nx, ny) not in cells:
                    canvas[(nx, ny)] = OUTLINE
    canvas.update(cells)
