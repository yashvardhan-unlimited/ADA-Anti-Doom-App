"""Costumes for the robot, inspired by comic heroes: a face, headgear, and something on the chest or the back.

The colours are in pet_art.SKINS. These are ADA's own drawings of a small robot in a costume, without any logos.
Lengths are in squares. The head goes from 4 to 20 across and from 3 to 14 down.
"""
SKIN, SKIN_DARK, GOLD, GOLD_DARK, STEEL, STEEL_DARK, BLACK = "#efc19a", "#c98f68", "#e8b636", "#a87716", "#b4c0bd", "#66736f", "#14161b"

# name -> squares that its headgear needs above the head
MASKS = {"none": 0, "iron": 0, "doom": 1, "spider": 0, "cyclops": 0, "panther": 3, "captain": 0, "thunder": 3, "giant": 2, "claws": 4,
         "mercenary": 2, "sorcerer": 1, "titan": 1, "trickster": 5, "symbiote": 0, "tree": 3}
# The colour of the mouth and of closed eyes. The others use their light
MASK_INK = {"doom": STEEL_DARK, "spider": BLACK, "cyclops": "#8a3f32", "panther": "#c9d2dc", "captain": "#8a3f32", "thunder": "#8a3f32", "giant": "#1f4312", "claws": "#8a3f32",
            "mercenary": BLACK, "sorcerer": "#7c3a2e", "titan": "#4b2769", "trickster": "#8a3f32", "tree": "#3b220f", "iron": "#5c3b08"}


def mix(colour, other, part):
    return "#%02x%02x%02x" % tuple(round(a + (b - a) * part) for a, b in zip(bytes.fromhex(colour[1:]), bytes.fromhex(other[1:])))


def back(pen, mask):
    """Behind the body."""
    if mask == "mercenary":  # two swords
        for n in range(24):
            x, y, tone, wide = 1 + n / 2, 1 + n / 2, "#5b5f6b" if n < 4 else GOLD if n == 4 else STEEL, 1.5 * (n == 4)
            pen.box(x - wide, y, x + 1 + wide, y + 0.5, tone)
            pen.box(23 - x - wide, y, 24 - x + wide, y + 0.5, tone)
    elif mask == "sorcerer":  # a cloak with a high collar
        for x1, x2 in ((3, 7), (17, 21)):
            pen.round(x1, 11, x2, 16, "#b9252c", (1, 0.5))
        pen.round(4, 14, 20, 18, "#b9252c")
        pen.box(3.5, 17, 20.5, 22, "#9c1c24")
        for x in (4.5, 6, 17.5, 19):
            pen.box(x, 17, x + 0.5, 22, "#6d1118")


def chest(pen, mask):
    """On the body, under the battery."""
    box = pen.box
    if mask == "iron":
        for x in (6.5, 15.5):
            box(x, 18.5, x + 1.5, 21, GOLD)
        box(15.5, 15, 17.5, 16, "#7d141b")
    elif mask == "doom":
        box(6, 19.5, 18, 21, "#6b4a22")  # a belt
        box(16, 15, 17, 16, GOLD)
    elif mask == "spider":
        for x in (6, 16):
            box(x, 16, x + 2, 21, "#2456a6")
        for y in (15, 17, 19):
            box(15, y, 16, y + 0.25, "#7a1119")
        box(6.5, 14.5, 17.5, 15, "#7a1119")
    elif mask == "cyclops":
        for n in range(12):  # a strap across
            box(6 + n, 14.5 + n * 0.5, 7.5 + n, 15.5 + n * 0.5, GOLD)
        box(6, 19.5, 18, 21, GOLD)
    elif mask == "panther":  # a necklace of claws
        pen.rows(6.5, 14, ("a.a.a.a.a.a.a.a.a.a.a", "aaaaaaaaaaaaaaaaaaaaa", ".a.a.a.a.a.a.a.a.a.a."), {"a": "#cfd8e2"})
        box(16, 17, 17, 17.5, "#8a63e0")
        box(16, 18.5, 17, 19, "#8a63e0")
    elif mask == "captain":
        for x in range(6, 18):
            box(x, 18, x + 1, 21, "#f3f5f4" if x % 2 else "#c22f36")
        box(6, 17.5, 18, 18, "#f3f5f4")
    elif mask == "thunder":
        for x, y in ((6.5, 15), (6.5, 18), (15.5, 15), (15.5, 18)):  # discs
            pen.round(x, y, x + 1.5, y + 1.5, "#dfe7ea", (0.5,))
    elif mask == "giant":
        box(6, 18, 18, 21.5, "#6b4aa3")
        for x in (7, 11, 16):
            box(x, 18, x + 0.5, 20, "#4c3180")
    elif mask == "claws":
        for y in (15, 17, 19):  # tiger stripes at the sides
            box(6, y, 7.5, y + 0.75, BLACK)
            box(16, y, 18, y + 0.75, BLACK)
        box(6, 20, 18, 21, "#b9252c")
    elif mask == "mercenary":
        box(6, 14.5, 7.5, 21, "#2c2d33")
        box(16, 14.5, 18, 19, "#2c2d33")
        box(6, 19.5, 18, 21, "#6b4a22")
    elif mask == "sorcerer":
        box(6, 19.5, 18, 21, "#6b4a22")
        for x in (6.5, 16):
            box(x, 15, x + 0.5, 19, GOLD)
    elif mask == "titan":
        for x in (6, 15.5):
            box(x, 14.5, x + 2.5, 16.5, GOLD)
            box(x, 16, x + 2.5, 16.5, GOLD_DARK)
        box(6, 20, 18, 21, GOLD)
    elif mask == "trickster":
        box(6, 14.5, 8, 21, "#1c2420")
        for y in (15.5, 17.5, 19.5):
            box(15.5, y, 18, y + 0.75, GOLD)
    elif mask == "symbiote":
        for n in range(4):  # pale legs around the battery
            box(6 + n % 2 * 0.5, 15 + n * 1.5, 7.5, 15.5 + n * 1.5, "#e6ebee")
            box(16, 15 + n * 1.5, 17.5 - n % 2 * 0.5, 15.5 + n * 1.5, "#e6ebee")
    elif mask == "tree":
        for x, y in ((6.5, 16), (16.5, 15), (17, 18), (7, 19)):
            box(x, y, x + 0.5, y + 2, "#5a3819")
        pen.round(15.5, 19, 18, 21, "#5fa045", (0.5,))


def headgear(pen, mask, front):
    """front: over the head, or else behind it."""
    box, rows = pen.box, pen.rows
    if not front:
        if mask == "panther":
            for x in (4.5, 15.5):
                rows(x, 0.5, ("..aa..", ".aaaa.", ".abba.", "aabbaa", "aabbaa", "aabbaa") if x < 9 else ("...aa...", "..aaaa..", "..abba..", ".aabbaa.", ".aabbaa.", ".aabbaa."),
                     {"a": "#3b3e4a", "b": "#7a5bc4"})
        elif mask == "claws":  # tall fins at the temples
            for n in range(12):
                wide = 0.5 + n * 0.3
                y = -1 + n / 2
                box(2 + n * 0.12, y, 2 + n * 0.12 + wide, y + 0.5, BLACK)
                box(22 - n * 0.12 - wide, y, 22 - n * 0.12, y + 0.5, BLACK)
        elif mask == "trickster":  # long horns that bend inwards
            for n, (dx, y) in enumerate(((1.5, -2), (0.8, -1.5), (0.3, -1), (0, -0.5), (0, 0), (0.2, 0.5), (0.6, 1), (1.2, 1.5), (2, 2), (2.8, 2.5), (3.6, 3))):
                wide = 0.5 + n * 0.15
                box(3 + dx, y, 3 + dx + wide, y + 0.5, "#ffe08a" if n < 4 else GOLD)
                box(21 - dx - wide, y, 21 - dx, y + 0.5, "#ffe08a" if n < 4 else GOLD)
        elif mask == "tree":
            for x, y in ((7, 1), (11, 0.5), (15.5, 1)):
                box(x, y, x + 1, 4, "#6d4526")
            rows(5.5, 0, (".aaa", "aaab", ".bb."), {"a": "#7ccf5a", "b": "#3f8a35"})
            rows(11.5, 0, ("..aaa", ".aaab", "..bb."), {"a": "#7ccf5a", "b": "#3f8a35"})
            rows(16, 0.5, (".aaa.", "aaab.", ".bb.."), {"a": "#7ccf5a", "b": "#3f8a35"})
        return
    if mask == "doom":  # a hood
        pen.round(3, 2.5, 21, 6, "#2f6e40", (2, 1.5, 1, 0.5))
        box(5.5, 2.5, 18, 3, "#5aa874")
        for x in (3, 18.5):
            box(x, 5, x + 2.5, 14, "#2f6e40")
        box(3, 5, 3.5, 13.5, "#5aa874")
        box(5, 6, 5.5, 14, "#173f22")
        box(18.5, 6, 19, 14, "#173f22")
    elif mask == "captain":  # small wings
        for x, picture in ((1.5, ("aaaaa..", ".aaaaa.", "..aaaaa", "...aaaa")), (19, ("..aaaaa", ".aaaaa.", "aaaaa..", "aaaa..."))):
            rows(x, 6.5, picture, {"a": "#f3f5f4"})
    elif mask == "thunder":
        pen.round(4, 2.5, 20, 6.5, STEEL, (1.5, 1, 0.5))
        box(5.5, 2.5, 18, 3, "#f1f5f6")
        box(4, 6, 20, 6.5, STEEL_DARK)
        for x in (3.5, 18.5):
            box(x, 6.5, x + 2, 13.5, "#e6bf55")  # long hair
            box(x + 1, 7, x + 1.5, 13.5, "#b88d2c")
        rows(1, 0, ("a.......", "aa......", "aaab....", ".aaab...", ".aaaab..", "..aaaab.", "...aaab."), {"a": "#ffffff", "b": "#c5d0d4"})
        rows(19, 0, (".......a", "......aa", "....baaa", "...baaa.", "..baaaa.", ".baaaa..", ".baaa..."), {"a": "#ffffff", "b": "#c5d0d4"})
    elif mask == "giant":
        rows(4, 1, ("....aa...aaa....aaa..aa.....", "..aaaaa.aaaaa..aaaaaaaaaa...", ".aaaaaaaaaaaaaaaaaaaaaaaaa..", ".aabaaaaabaaaaaaabaaaaaabaa.", "aaaaaaaaaaaaaaaaaaaaaaaaaaaa", "aaaa.aaa..aaaa..aaaa..aaaaaa",
                    ".aa...a....aa....aa....aaaa."), {"a": "#1d2b16", "b": "#3c5430"})
    elif mask == "sorcerer":
        pen.round(4, 2.5, 20, 6, "#2a2220", (1.5, 1, 0.5))
        box(7, 3, 14, 3.5, "#5a4a44")
        for x in (4, 18.5):
            box(x, 5.5, x + 1.5, 9.5, "#d5d9dc")  # grey temples
    elif mask == "titan":
        pen.round(4, 2.5, 20, 6, GOLD, (1.5, 1, 0.5))
        box(5.5, 2.5, 18, 3, "#ffe08a")
        box(11, 2.5, 13, 6, GOLD_DARK)
        for x in (3.5, 18.5):
            box(x, 5, x + 2, 12.5, GOLD)
            box(x + 1.5, 6, x + 2, 12.5, GOLD_DARK)
    elif mask == "trickster":
        for x in (4, 18.5):
            box(x, 5, x + 1.5, 13.5, "#1c1a1e")  # black hair
        rows(4, 2.5, ("...aaaaaaaaaaaaaaaaaaaaaaaaaa...", ".aabbbbbbbbbbbbbbbbbbbbbbbbbbaa.", "abbbbbbbbbbbbbbbbbbbbbbbbbbbbbba", "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb", "cccccccccccccbbbbbbccccccccccccc", "..............bbbb..............", "...............bb..............."),
             {"a": "#ffe08a", "b": GOLD, "c": GOLD_DARK})
    elif mask == "tree":
        for x, y, long in ((5, 4, 2), (7.5, 3.5, 1), (17, 3.5, 1.5), (18.5, 5, 3), (4.5, 9, 2.5), (18.8, 10, 2)):
            box(x, y, x + 0.5, y + long, "#5a3819")


def mask_face(box, soft, mask, figure):
    """What covers the face. It moves with the head."""
    if mask == "iron":
        soft(6.3, 4.8, 17.7, 13.4, GOLD_DARK, 1)
        soft(6.3, 4.8, 17.4, 13, GOLD, 1)
        box(7.3, 4.8, 16.5, 5.3, "#ffe08a")
        for x in (6.3, 16.2):  # the red cheeks
            box(x, 10.6, x + 1.5, 13.4, "#8c1a21")
        box(10.6, 4.6, 13.4, 6.2, "#b3242c")
        box(11.2, 6.2, 12.8, 6.8, "#b3242c")
        box(9.2, 12.3, 14.8, 12.7, GOLD_DARK)
        box(6.8, 9.9, 10.8, 10.2, GOLD_DARK)
        box(13.2, 9.9, 17.2, 10.2, GOLD_DARK)
        if figure.mouth == "dot":
            box(10, 11.4, 14, 11.8, "#5c3b08")
    elif mask == "doom":
        soft(6, 4.6, 18, 13.8, STEEL_DARK, 1)
        soft(6.3, 4.8, 17.4, 13.4, STEEL, 1)
        box(7.2, 5, 16.4, 5.4, "#e6edeb")
        for x in (6.8, 16.6):
            for y in (6, 9.8, 12):
                box(x, y, x + 0.5, y + 0.5, "#3d4845")  # rivets
        box(6.8, 6.8, 11.2, 7.3, STEEL_DARK)  # stern brows
        box(12.8, 6.8, 17.2, 7.3, STEEL_DARK)
        box(11.4, 7, 12.6, 10.4, "#d3dcd9")  # the nose
        box(12.3, 7.4, 12.6, 10.6, STEEL_DARK)
    elif mask == "spider":
        web = "#7a1119"
        for x in (6, 8.4, 11.85, 15.3, 17.7):  # the web: lines down, and rows that sag
            box(x, 3.6 if 8 < x < 16 else 5, x + 0.3, 13.6, web)
        for y in (4.6, 6.8, 9, 11.2, 13):
            for n in range(7):
                sag = (0, 0.35, 0.1, -0.1, 0.1, 0.35, 0)[n]
                box(5.4 + n * 1.88, y + sag, 7.3 + n * 1.88, y + sag + 0.3, web)
    elif mask in ("cyclops", "claws", "captain"):
        soft(7.6, 10, 16.4, 13.8, SKIN_DARK, 0.6)
        soft(7.8, 10, 16.2, 13.4, SKIN, 0.6)
        if mask == "captain":
            for x in (6.5, 12.5):  # the holes of the helmet
                soft(x, 5.7, x + 5, 10.3, SKIN, 0.7)
            for n in range(4):  # ADA's arrow, where he would have a letter
                box(12 - 0.35 * (n + 1), 3.4 + n * 0.4, 12 + 0.35 * (n + 1), 3.8 + n * 0.4, "#ffffff")
        elif mask == "claws":
            for n in range(5):  # the black around the eyes sweeps up to the fins
                box(5 - n * 0.2, 4.6 + n * 0.6, 7.4 + n * 0.9, 5.2 + n * 0.6, BLACK)
                box(16.6 - n * 0.9, 4.6 + n * 0.6, 19 + n * 0.2, 5.2 + n * 0.6, BLACK)
            soft(6.3, 6.6, 11.6, 10, BLACK, 0.7)
            soft(12.4, 6.6, 17.7, 10, BLACK, 0.7)
    elif mask == "panther":
        soft(8.4, 9.6, 15.6, 13.6, "#3b3e4a", 1)
        box(11.2, 9.8, 12.8, 10.6, "#565b6a")
        for a, b, c in ((11.8, 3.6, 7), (9.4, 4, 5.8), (14.2, 4, 5.8)):
            box(a, b, a + 0.4, c, "#7f8796")
        for x in (7, 15.4):
            box(x, 11, x + 1.6, 11.3, "#7f8796")
    elif mask == "mercenary":
        for x in (6, 12.6):
            soft(x, 5.4, x + 5.4, 11.4, BLACK, 1.1)
        box(11.85, 3.6, 12.15, 13.6, "#7a1119")
    elif mask == "symbiote":
        soft(5, 4, 19, 13.6, "#0d0e13", 1)
        box(7, 4.2, 14, 4.6, "#3a3e4d")
    elif mask == "tree":
        soft(6, 5, 18, 13.5, "#a87545", 1.2)
        for x, y, long in ((7, 11.6, 1.4), (16.2, 11, 2), (11.8, 5.2, 1.6), (9.6, 5, 0.8)):
            box(x, y, x + 0.4, y + long, "#6d4526")
    else:  # a bare face
        tone, shade = {"giant": ("#6fbb49", "#3f7d28"), "titan": ("#a184c9", "#6b4f96"), "trickster": ("#f2d3b8", "#c79c7c")}.get(mask, (SKIN, SKIN_DARK))
        soft(5.6, 5.4, 18.4, 13.8, shade, 1)
        soft(5.8, 5.2, 18.2, 13.4, tone, 1)
        hair = {"giant": "#1d2b16", "thunder": "#b88d2c", "sorcerer": "#2a2220", "titan": shade, "trickster": "#1c1a1e"}[mask]
        for x, inner in ((7, 1), (13, 0)):  # the brows
            box(x, 5.4, x + 4, 5.9, hair)
            if mask in ("giant", "titan"):
                box(x + 2 * inner, 5.8, x + 2 + 2 * inner, 6.4, hair)
        if mask == "thunder":
            soft(8, 10.4, 16, 14, "#e6bf55", 0.8)
            soft(9.4, 10.4, 14.6, 12.6, tone, 0.4)
        elif mask == "sorcerer":
            box(9.6, 10.3, 14.4, 10.7, hair)
            for x in (9.4, 14.1):
                box(x, 10.5, x + 0.5, 12, hair)
            soft(11, 12.3, 13, 14, hair, 0.3)
        elif mask == "titan":
            for n in range(6):
                box(8.4 + n * 1.35, 12.4, 8.8 + n * 1.35, 13.6, shade)


# Half rows of an eye that comes to a point at its outer, upper end: (from, to) for the left one, 0 is its outer edge
LENSES = {"spider": ((0, 2.2), (0, 3.2), (0.1, 4), (0.4, 4.5), (0.8, 4.8), (1.3, 4.8), (1.9, 4.6), (2.6, 4.1)),
          "panther": ((0, 1), (0.3, 2.6), (0.9, 3.8), (1.8, 4.4), (2.9, 4.4)),
          "claws": ((0, 1.2), (0.2, 2.8), (0.7, 3.8), (1.5, 4.2)),
          "mercenary": ((0.5, 2.6), (0.4, 3.2), (0.6, 3.4), (1, 3.2)),
          "symbiote": ((0, 1.4), (0, 2.6), (0.2, 3.8), (0.5, 4.8), (0.3, 5.2), (1, 5.2), (0.8, 4.8), (1.8, 4.2), (1.6, 3))}


def mask_eyes(box, soft, mask, figure, glow, shut):
    """Eyes that belong to a mask. Returns False if this one has ordinary eyes."""
    (aside, up), lid, happy = figure.look, figure.lid, figure.eyes == "happy"
    if mask == "doom":  # a grille for a mouth, with light behind it when he speaks
        light = {"talk": (0.2, 0.7, 0.4, 0.9)[figure.step], "open": 0.8, "yawn": 1, "smile": 0.35}.get(figure.mouth, 0)
        soft(8.8, 11, 15.2, 13, mix("#1c2422", glow, light), 0.4)
        for n in range(5):
            box(9.7 + n * 1.1, 11.1, 10.1 + n * 1.1, 12.9, STEEL)
    elif mask == "symbiote":  # its grin is always there
        wide = {"talk": (0.5, 1, 0.7, 1.2)[figure.step], "open": 1, "yawn": 1.4}.get(figure.mouth, 0.4)
        soft(7, 10.6, 17, 12.4 + wide, "#7d1f2c", 0.5)
        for n in range(9):
            box(7.3 + n * 1.08, 10.7, 7.9 + n * 1.08, 11.5, "#f3f5f4")
            box(7.8 + n * 1.05, 11.7 + wide, 8.3 + n * 1.05, 12.3 + wide, "#f3f5f4")
    if figure.eyes == "dizzy":
        return False
    if mask == "cyclops":
        soft(5, 6.2, 19, 10.2, GOLD_DARK, 0.6)
        soft(5, 6, 19, 9.8, GOLD, 0.6)
        box(5.8, 6.1, 17.8, 6.5, "#ffe08a")
        high = 0.15 if shut else 0.6 if happy else 0.95 - 0.7 * lid
        soft(6, 8 - high, 18, 8 + high, "#7a0f12", 0.3)
        if not shut:
            box(6.4, 8 - high * 0.6, 17.6, 8 + high * 0.6, "#ff3b30")
            box(10 + aside * 3, 8 - high * 0.6, 14 + aside * 3, 8 + high * 0.6, "#ffb3a6")
        return True
    if mask in ("iron", "doom"):
        for x, inner in ((7, 1), (13, 0)):
            box(x, 7.5, x + 4, 9.5, "#1a1412")
            if happy:
                box(x + 0.4, 8.3, x + 1.4, 9, glow)
                box(x + 1.2, 7.8, x + 2.8, 8.4, glow)
                box(x + 2.6, 8.3, x + 3.6, 9, glow)
            elif shut:
                box(x + 0.4, 8.7, x + 3.6, 9, glow)
            else:
                a, top = x + 0.6 + aside * 0.4, 7.8 + lid * 0.8 + up * 0.15
                box(a, top, a + 2.8, 9.2 + up * 0.15, glow)
                box(a + 1.4 * inner, top - 0.01, a + 1.4 + 1.4 * inner, top + 0.4, "#1a1412")  # they slant, so it looks stern
                box(a + 0.8 + aside * 0.4, 8.4, a + 2 + aside * 0.4, 9, "#ffffff")
        return True
    rows = LENSES.get(mask)
    if not rows:
        return False
    top = {"spider": 5.7, "panther": 6.7, "claws": 7.2, "mercenary": 7.3, "symbiote": 5.4}[mask] + up * 0.35
    white, count = "#dfe6ff" if mask == "panther" else "#f6f8f7", len(rows)
    squeeze = 0.12 if shut else 1 - 0.75 * lid
    for right in (False, True):
        def row(a, b, y1, y2, colour, more=0.0):
            a, b = 6.6 + a + aside * 0.5 - more, 6.6 + b + aside * 0.5 + more
            if right:
                a, b = 24 - b + aside, 24 - a + aside
            box(a, y1 - more, b, y2 + more, colour)
        middle = top + count / 4
        lines = [(a, b, middle + (n / 2 - count / 4) * squeeze) for n, (a, b) in enumerate(rows)]
        if happy:  # the lower half goes, as when I smile
            lines = [(a, b, y + 0.5) for a, b, y in lines[:max(2, count // 2)]]
        if mask in ("spider", "claws"):
            for a, b, y in lines:
                row(a, b, y, y + 0.5 * squeeze + 0.02, BLACK, 0.5)
        for a, b, y in lines:
            row(a, b, y, y + 0.5 * squeeze + 0.02, white)
    return True
