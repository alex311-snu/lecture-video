"""Pillow artwork shared by preview and video rendering."""

from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT, FPS = 1920, 1080, 24
INK = "#F2F3F0"
MUTED = "#A6B5B7"
ACCENTS = ("#A7E2D0", "#FFD898", "#CFC9FF", "#9CD9FF")
ICONS = {"note", "search", "question", "check", "cross", "white-swan",
         "black-swan", "rain", "sun", "pin"}
PANEL = (958, 200, 1808, 823)


class Fonts:
    def __init__(self, directory):
        directory = Path(directory)
        self.files = {}
        for weight in ("Regular", "Bold"):
            for extension in ("otf", "ttf"):
                path = directory / f"Pretendard-{weight}.{extension}"
                if path.is_file():
                    self.files[weight] = path
                    break
            else:
                raise ValueError(f"Pretendard-{weight}.otf 또는 .ttf 파일이 필요합니다.")

    @lru_cache(maxsize=64)
    def get(self, size, bold=False):
        return ImageFont.truetype(str(self.files["Bold" if bold else "Regular"]), size)


def wrap(text, font, width):
    lines = []
    for paragraph in text.splitlines():
        line = ""
        for word in paragraph.split():
            phrase = f"{line} {word}".strip()
            if font.getlength(phrase) <= width:
                line = phrase
                continue
            if line:
                lines.append(line)
            line = ""
            for char in word:
                if font.getlength(line + char) > width:
                    lines.append(line)
                    line = ""
                line += char
        lines.append(line)
    return lines


def label(draw, fonts, text, box, sizes, color=INK, bold=False,
          max_lines=1, center=False, middle=False):
    left, top, right, bottom = box
    sizes = range(sizes[0], sizes[1] - 1, -2)
    for size in sizes:
        font = fonts.get(size, bold)
        lines = wrap(text, font, right - left)
        leading = round(size * 1.24)
        height = size + (len(lines) - 1) * leading
        if len(lines) <= max_lines and height <= bottom - top:
            x = (left + right) // 2 if center else left
            y = top + (bottom - top - height) // 2 if middle else top
            for line in lines:
                draw.text((x, y), line, font=font, fill=color,
                          anchor="mt" if center else "lt")
                y += leading
            return
    raise ValueError(f"화면에 맞게 이 문구를 줄여 주세요: {text}")


def symbol(canvas, fonts, name, x, y, accent):
    """Draw an original 128 px icon on a circular plate."""
    tile = Image.new("RGBA", (256, 256))
    draw = ImageDraw.Draw(tile)
    draw.ellipse((3, 3, 252, 252), fill="#1F3038", outline="#40565D", width=3)
    pale = "#F0F9F6"
    if name in {"white-swan", "black-swan"}:
        bird = "#F4F4E5" if name == "white-swan" else "#79889A"
        wing = "#D2DFDC" if name == "white-swan" else "#516071"
        draw.arc((20, 152, 234, 207), 11, 164, fill="#597E86", width=4)
        draw.polygon([(43, 139), (68, 146), (108, 128), (168, 133),
                      (180, 159), (158, 178), (100, 184), (63, 169)], fill=bird)
        draw.ellipse((65, 140, 175, 182), fill=bird)
        draw.polygon([(68, 146), (137, 146), (164, 160), (123, 175), (92, 166)], fill=wing)
        draw.line([(165, 151), (169, 135), (163, 112), (155, 94), (155, 76),
                   (166, 62), (183, 63)], fill=bird, width=23, joint="curve")
        draw.ellipse((166, 51, 199, 81), fill=bird)
        draw.polygon([(194, 59), (219, 73), (194, 75)], fill="#EABD78")
        draw.ellipse((182, 60, 189, 67), fill="#15222B")
    elif name == "rain":
        draw.ellipse((53, 102, 116, 155), fill=accent)
        draw.ellipse((79, 68, 159, 154), fill=accent)
        draw.ellipse((135, 94, 203, 155), fill=accent)
        draw.rounded_rectangle((77, 119, 173, 154), radius=9, fill=accent)
        for x_drop in (83, 125, 167):
            draw.line((x_drop + 9, 176, x_drop, 199), fill=pale, width=7)
    elif name == "sun":
        draw.ellipse((89, 89, 167, 167), fill=accent)
        for a, b, c, d in ((128, 58, 128, 76), (128, 180, 128, 198), (58, 128, 76, 128),
                            (180, 128, 198, 128), (78, 78, 92, 92), (164, 164, 178, 178),
                            (78, 178, 92, 164), (164, 92, 178, 78)):
            draw.line((a, b, c, d), fill=accent, width=7)
    elif name == "pin":
        draw.polygon([(83, 124), (173, 124), (128, 201)], fill=accent)
        draw.ellipse((80, 60, 176, 157), fill=accent)
        draw.ellipse((108, 87, 148, 127), fill="#1F3038")
    elif name == "search":
        draw.ellipse((64, 63, 161, 160), outline=accent, width=11)
        draw.line((147, 147, 193, 193), fill=accent, width=13)
    elif name == "note":
        draw.rounded_rectangle((76, 61, 180, 195), radius=12, outline=accent, width=8)
        for yy in (100, 128, 156):
            draw.line((99, yy, 156, yy), fill=pale, width=6)
    elif name == "question":
        draw.text((128, 128), "?", font=fonts.get(136, True), fill=accent, anchor="mm")
    elif name == "check":
        draw.line([(67, 131), (109, 168), (192, 83)], fill=accent, width=14, joint="curve")
    elif name == "cross":
        draw.line((82, 82, 174, 174), fill=accent, width=14)
        draw.line((82, 174, 174, 82), fill=accent, width=14)
    else:
        raise ValueError(f"지원하지 않는 그림: {name}")
    tile = tile.resize((128, 128), Image.Resampling.LANCZOS)
    canvas.paste(tile, (x - 64, y - 64), tile)


def scene_base(fonts, title, scenes, index):
    scene = scenes[index]
    accent = ACCENTS[index % len(ACCENTS)]
    frame = Image.new("RGB", (WIDTH, HEIGHT), "#111D24")
    draw = ImageDraw.Draw(frame)
    for row in range(27):
        shade = (17 + row // 5, 29 + row // 5, 36 + row // 4)
        draw.rectangle((0, row * 40, WIDTH, row * 40 + 39), fill=shade)
    draw.rounded_rectangle((112, 93, 137, 118), radius=6, fill=accent)
    label(draw, fonts, title, (158, 90, 1480, 125), (30, 22), bold=True)
    label(draw, fonts, f"{index + 1:02d} / {len(scenes):02d}",
          (1680, 92, 1808, 126), (27, 23), color=MUTED, center=True)
    draw.line((112, 152, 1808, 152), fill="#405057", width=2)
    label(draw, fonts, scene["topic"], (112, 230, 885, 270), (28, 22), color=accent, bold=True)
    label(draw, fonts, scene["heading"], (107, 301, 900, 575), (99, 52), bold=True, max_lines=2)
    draw.line((112, 589, 181, 589), fill=accent, width=4)
    if scene.get("detail"):
        label(draw, fonts, scene["detail"], (112, 625, 858, 752), (38, 30),
              color=MUTED, max_lines=2)

    left, top, right, bottom = PANEL
    draw.rounded_rectangle((left, top + 7, right, bottom + 7), radius=34, fill="#0F1C23")
    draw.rounded_rectangle(PANEL, radius=34, fill="#192830", outline="#3F525B", width=2)
    for x in range(left + 27, right - 21, 23):
        for y in range(top + 27, bottom - 20, 23):
            draw.ellipse((x, y, x + 2, y + 2), fill="#2F434B")

    draw.rounded_rectangle((112, 853, 1808, 1005), radius=24, fill="#10191E", outline="#43545A", width=2)
    draw.line((112, 1036, 1808, 1036), fill="#415055", width=3)
    track_width = (1808 - 112) / len(scenes)
    draw.line((112, 1036, round(112 + track_width * (index + 1)) - 2, 1036), fill=accent, width=3)
    for marker in range(1, len(scenes)):
        x = round(112 + track_width * marker)
        draw.line((x, 1031, x, 1041), fill="#111D24", width=5)
    return frame


def beat_art(fonts, base, beat, accent):
    """Pre-render all text and cards. The same artwork feeds both output modes."""
    plate = base.copy()
    draw = ImageDraw.Draw(plate)
    font = fonts.get(28, True)
    draw.text((996, 236), "핵심 도식", font=font, fill=accent, anchor="lt")
    draw.line((996, 279, 1770, 279), fill="#405159", width=2)
    draw.line((996, 686, 1770, 686), fill="#405159", width=2)
    if beat.get("supplement"):
        draw.rounded_rectangle((140, 874, 237, 908), radius=11, fill=accent)
        label(draw, fonts, "(보충)", (140, 874, 237, 908), (22, 20), color="#122027",
              center=True, middle=True, bold=True)
    label(draw, fonts, beat["subtitle"], (258, 875, 1662, 983), (50, 42),
          bold=True, max_lines=2, center=True, middle=True)

    nodes = beat["nodes"]
    gap = 43
    width = min(510, (774 - gap * (len(nodes) - 1)) // len(nodes))
    left = 1383 - (len(nodes) * width + (len(nodes) - 1) * gap) // 2
    layers = []
    for idx, node in enumerate(nodes):
        x = left + idx * (width + gap)
        tile = Image.new("RGBA", (width + 1, 324))
        art = ImageDraw.Draw(tile)
        art.rounded_rectangle((0, 0, width, 322), radius=24, fill="#25383F",
                              outline="#49626A", width=2)
        symbol(tile, fonts, node["icon"], width // 2, 117, accent)
        label(art, fonts, node["label"], (15, 190, width - 15, 264), (40, 30),
              bold=True, center=True, middle=True, max_lines=2)
        if node.get("hint"):
            label(art, fonts, node["hint"], (12, 275, width - 12, 305), (25, 19),
                  color=MUTED, center=True, middle=True)
        layers.append((tile, x, 313, idx * 0.055))
        if idx:
            arrow = Image.new("RGBA", (33, 26))
            art = ImageDraw.Draw(arrow)
            if beat.get("connector") == "or":
                art.text((16, 13), "또는", font=fonts.get(18, True), fill=accent, anchor="mm")
            else:
                art.line([(2, 13), (29, 13)], fill=accent, width=3)
                art.line([(20, 5), (29, 13), (20, 21)], fill=accent, width=3)
            layers.append((arrow, x - 38, 462, idx * 0.055))

    summary = Image.new("RGBA", (774, 73))
    art = ImageDraw.Draw(summary)
    art.rounded_rectangle((0, 0, 773, 72), radius=15, fill="#213842")
    art.rectangle((0, 15, 4, 57), fill=accent)
    label(art, fonts, beat["summary"], (22, 2, 756, 70), (33, 26),
          color=accent, bold=True, max_lines=2, middle=True)
    layers.append((summary, 996, 713, 0.18))
    return plate, layers


def paint(art, time):
    plate, layers = art
    frame = plate.copy()
    for tile, x, y, delay in layers:
        progress = min(1.0, max(0.0, (time - delay) / 0.38))
        if progress == 0:
            continue
        amount = 1 - (1 - progress) ** 3
        alpha = tile.getchannel("A")
        if progress < 1:
            alpha = alpha.point(lambda value: round(value * amount))
        frame.paste(tile, (x, y + round((1 - amount) * 34)), alpha)
    return frame
